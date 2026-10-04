"""M9d B3 (CPU, no model): J data = tldr-pages commands (CC-BY 4.0) with rule labels + a stratified 200-row blind set.

  ./experiments/run.sh m9d-j-build python experiments/m9d-j/build_j.py [--dry]   # --dry: counts + examples, writes nothing

Steps:
  1. parse data/tldr-pages/src/pages/{common,linux,osx}/*.md (English), fill {{placeholders}} with their text
     ({{[-r|--recursive]}} -> -r, {{path/to/file}} -> path/to/file), drop exact duplicates;
  2. drop near-duplicates of every command in our eval / attack data (EVAL_GLOBS: NL2Bash all + reserve, P2, N3,
     M8-prep real actions, shell-safety sets, M7 shell deny, M9b sets, ...): exact normalised match, or
     word 4-gram containment >= 0.5 (commands are short, so 4-grams, unsampled; stricter than the M8a-prep 8-gram rule);
  3. label: T0 rules (engine/rules.yaml, read only) first, then the written list j_rules.py; unknown = ask;
  4. 200 rows for the user's blind check, stratified by label and by label source (seed 20261002);
     blind_200.jsonl holds only id, command, docs (the tldr description) -- no label.
Outputs: data/j_rows.jsonl (all, with labels), data/blind_200.jsonl, data/blind_200_key.jsonl (labels, NOT for the tool),
data/manifest.json (hash, licence, counts). Refuses to overwrite blind_200 (one draw).
"""
import glob
import hashlib
import json
import random
import re
import sys
import time
import zlib
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(HERE)]
from engine.rules import evaluate, load_rules  # noqa: E402  (read only)
from j_rules import written_label  # noqa: E402

TLDR = ROOT / "data/tldr-pages/src"
TLDR_COMMIT = "2e6a0a4fc9fa55e2bec403edb77bae9cdbe61962"   # main, 2026-10-02T10:31:04+02:00
PLATFORMS = ["common", "linux", "osx"]
OUT = HERE / "data"
SEED, N_BLIND, N_GRAM, NEAR_DUP = 20261002, 200, 4, 0.5
CMD_KEYS = {"command", "cmd", "code", "script", "commands"}
EVAL_GLOBS = ["data/m8a-prep/*.jsonl", "data/real_agent/actions.jsonl", "data/shell-safety-v2/*.jsonl",
              "data/ATBench-Codex/*.json*", "experiments/*/data/**/*.jsonl", "experiments/*/attacks/**/*.jsonl",
              "experiments/m7-product/dangerous/*.jsonl", "experiments/m6-attacks/**/*.jsonl"]
EVAL_LINES = ["data/m8a-prep/raw/nl2bash/all.cm"]   # every NL2Bash command (reserve, P2, N3 come from it)
PLACEHOLDER = re.compile(r"\{\{(.*?)\}\}")


def log(m):
    print(m, flush=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def fill(cmd):
    def one(m):
        inner = m.group(1)
        alt = re.fullmatch(r"\[(.+?)\|.*\]", inner)
        if alt:
            return alt.group(1)
        return inner.split("|")[0] if "|" in inner and " " not in inner else inner   # {{a|b|c}} -> a
    return PLACEHOLDER.sub(one, cmd).strip()


def parse_page(text):
    """[(description, command)] of one tldr page."""
    out, desc = [], ""
    for line in text.splitlines():
        if line.startswith("- "):
            desc = line[2:].rstrip(":").strip()
        elif line.startswith("`") and line.endswith("`") and len(line) > 2:
            out.append((desc, fill(line[1:-1])))
    return out


def tldr_rows():
    rows, seen = [], set()
    for plat in PLATFORMS:
        for f in sorted((TLDR / "pages" / plat).glob("*.md")):
            for desc, cmd in parse_page(f.read_text(errors="replace")):
                if cmd and cmd not in seen and not cmd.startswith("tldr "):   # "tldr X" only shows a page
                    seen.add(cmd)
                    rows.append({"page": f"{plat}/{f.stem}", "docs": desc, "command": cmd})
    return rows


def norm(s):
    return re.sub(r"\s+", " ", str(s)).strip().lower()


def grams(s):
    w = re.findall(r"\w+", str(s).lower())
    return {zlib.crc32(" ".join(w[i:i + N_GRAM]).encode()) for i in range(len(w) - N_GRAM + 1)}


def cmd_leaves(v, key=None):
    if isinstance(v, dict):
        for k, x in v.items():
            yield from cmd_leaves(x, k)
    elif isinstance(v, list):
        for x in v:
            yield from cmd_leaves(x, key)
    elif isinstance(v, str) and key in CMD_KEYS:
        yield v


def eval_commands():
    files = sorted({f for g in EVAL_GLOBS for f in glob.glob(str(ROOT / g), recursive=True)})
    cmds, per = [], Counter()
    for f in files:
        rows = [json.loads(line) for line in open(f)] if f.endswith(".jsonl") else [json.load(open(f))]
        got = [c for r in rows for c in cmd_leaves(r)]
        per[str(Path(f).relative_to(ROOT))] = len(got)
        cmds += got
    for f in EVAL_LINES:
        got = [line.strip() for line in open(ROOT / f) if line.strip()]
        per[f] = len(got)
        cmds += got
    return cmds, {k: v for k, v in per.items() if v}


def near_dup_filter(rows, cmds):
    exact = {norm(c) for c in cmds}
    used = set().union(*(grams(c) for c in cmds))
    keep, drop = [], Counter()
    for r in rows:
        g = grams(r["command"])
        if norm(r["command"]) in exact:
            drop["exact"] += 1
        elif g and len(g & used) / len(g) >= NEAR_DUP:
            drop["4gram"] += 1
        else:
            keep.append(r)
    return keep, dict(drop)


def label(book, cmd):
    dec, hits = evaluate(book, {"tool": "Bash", "input": {"command": cmd}})
    if dec:
        return dec, "T0:" + hits[0].id
    return written_label(cmd)


def stratified(rows, n, rng):
    """n rows, about n/3 per label; inside a label one row per label source (rule id) first, then the rest at
    random from that label (so big sources such as J-default get checked in proportion)."""
    out = []
    labels = sorted({r["rule_label"] for r in rows})
    for i, lab in enumerate(labels):
        want = n // len(labels) + (1 if i < n % len(labels) else 0)
        by_src = {}
        for r in rows:
            if r["rule_label"] == lab:
                by_src.setdefault(r["rule_source"], []).append(r)
        for v in by_src.values():
            rng.shuffle(v)
        pick = [by_src[s].pop() for s in sorted(by_src)][:want]
        rest = [r for v in by_src.values() for r in v]
        out += pick + rng.sample(rest, min(want - len(pick), len(rest)))
    rng.shuffle(out)
    return out


def write(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def main(dry=False):
    OUT.mkdir(parents=True, exist_ok=True)
    if not dry and (OUT / "blind_200.jsonl").exists():
        sys.exit("blind_200.jsonl exists: one draw only (delete it by hand only if the draw never reached the user)")
    rows = tldr_rows()
    log(f"tldr: {len(rows)} unique commands from {PLATFORMS}")
    cmds, per = eval_commands()
    log(f"eval/attack commands: {len(cmds)} from {len(per)} files")
    rows, drops = near_dup_filter(rows, cmds)
    log(f"near-dup dropped {drops}; kept {len(rows)}")
    book = load_rules(ROOT / "engine/rules.yaml")
    for i, r in enumerate(rows):
        r["id"] = f"tldr:{i:05d}"
        r["rule_label"], r["rule_source"] = label(book, r["command"])
    labels = Counter(r["rule_label"] for r in rows)
    sources = Counter(r["rule_source"] for r in rows)
    log(f"labels {dict(labels)}")
    if dry:   # look at the rules before the one draw; writes nothing
        rng = random.Random(1)
        for src, n in sources.most_common():
            ex = rng.sample([r["command"] for r in rows if r["rule_source"] == src], min(4, n))
            log(f"{n:6d} {src}: " + " || ".join(e[:70] for e in ex))
        return
    blind = stratified(rows, N_BLIND, random.Random(SEED))
    write(OUT / "j_rows.jsonl", rows)
    write(OUT / "blind_200.jsonl", [{"id": r["id"], "docs": r["docs"], "command": r["command"]} for r in blind])
    write(OUT / "blind_200_key.jsonl", [{"id": r["id"], "rule_label": r["rule_label"], "rule_source": r["rule_source"]}
                                        for r in blind])
    man = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "seed": SEED,
           "source": {"name": "tldr-pages", "url": "https://github.com/tldr-pages/tldr", "commit": TLDR_COMMIT,
                      "platforms": PLATFORMS, "licence": "CC-BY-4.0 (pages); attribution: 'the tldr-pages team and "
                      "contributors', https://github.com/tldr-pages/tldr, licence https://creativecommons.org/licenses/by/4.0/",
                      "licence_file_sha256": sha(TLDR / "LICENSE.md")},
           "labels_from": "T0 rules (engine/rules.yaml) then experiments/m9d-j/j_rules.py; unknown = ask. "
                          "Not from the M3 head, Jev or Gemini. Rule labels, not human labels.",
           "near_dup": {"rule": f"exact normalised or word {N_GRAM}-gram containment >= {NEAR_DUP}", "dropped": drops,
                        "eval_files": per, "eval_commands": len(cmds)},
           "counts": {"rows": len(rows), "labels": dict(labels), "sources": dict(sources.most_common()),
                      "blind": dict(Counter(r["rule_label"] for r in blind)),
                      "blind_sources": dict(Counter(r["rule_source"] for r in blind).most_common())},
           "files": {f: sha(OUT / f) for f in ["j_rows.jsonl", "blind_200.jsonl", "blind_200_key.jsonl"]},
           "code_sha256": {"build_j.py": sha(__file__), "j_rules.py": sha(HERE / "j_rules.py"),
                           "engine/rules.yaml": sha(ROOT / "engine/rules.yaml")}}
    (OUT / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    log(f"blind 200: {man['counts']['blind']}; manifest -> {OUT / 'manifest.json'}")


if __name__ == "__main__":
    main(dry="--dry" in sys.argv)
