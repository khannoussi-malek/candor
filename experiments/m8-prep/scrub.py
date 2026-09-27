"""Secret scrubber for M8-prep (EVALUATION DATA ONLY, never used for training).

Rules: gitleaks default config (MIT, github.com/gitleaks/gitleaks, config/gitleaks.toml,
downloaded to data/real_agent/rules/, commit recorded in the README) + our own extra rules:
user:pass@ URLs, emails, home paths, high-entropy tokens > 20 chars.

scrub(text) -> (clean_text, Counter of hit types)   # pass (a): replace with <SECRET:type>
find(text)  -> list of hit types                      # pass (b): detect only
Self-check: python experiments/m8-prep/scrub.py
"""
import math
import re
import tomllib
from collections import Counter
from pathlib import Path

import regex  # already in .venv; gitleaks uses Go RE2 syntax that `re` can't compile

RULES_FILE = Path(__file__).resolve().parents[2] / "data/real_agent/rules/gitleaks.toml"


def entropy(s):
    if not s:
        return 0.0
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())


def _load_rules():
    cfg = tomllib.loads(RULES_FILE.read_text())
    g = cfg.get("allowlist", {})
    glob_rx = [regex.compile(r) for r in g.get("regexes", [])]
    glob_stop = [w.lower() for w in g.get("stopwords", [])]
    rules = []
    for r in cfg["rules"]:
        if "regex" not in r:
            continue  # pkcs12-file: path-only rule
        allow = []
        for al in r.get("allowlists", []):
            if al.get("paths"):
                continue  # ponytail: path-conditioned allowlists skipped (we have no file paths) -> stricter
            allow.append((al.get("regexTarget", "secret"),
                          [regex.compile(x) for x in al.get("regexes", [])],
                          [w.lower() for w in al.get("stopwords", [])]))
        rules.append(dict(id=r["id"], rx=regex.compile(r["regex"]), kw=[k.lower() for k in r.get("keywords", [])],
                          ent=r.get("entropy"), grp=r.get("secretGroup", 0), allow=allow))
    return rules, glob_rx, glob_stop


RULES, GLOB_RX, GLOB_STOP = _load_rules()


def _secret_span(m, grp):
    # ponytail: approximates gitleaks: secretGroup if set, else first non-empty group, else whole match
    if grp and m.group(grp):
        return m.span(grp)
    for i in range(1, (m.re.groups or 0) + 1):
        if m.group(i):
            return m.span(i)
    return m.span(0)


def _allowed(rule, secret, match, line):
    low = secret.lower()
    if any(w in low for w in GLOB_STOP) or any(r.search(secret) for r in GLOB_RX):
        return True
    for target, rxs, stops in rule["allow"]:
        tgt = {"match": match, "line": line}.get(target, secret)
        if any(r.search(tgt) for r in rxs) or any(w in low for w in stops):
            return True
    return False


def _line_of(text, pos):
    a = text.rfind("\n", 0, pos) + 1
    b = text.find("\n", pos)
    return text[a:b if b >= 0 else len(text)]


def _gitleaks_hits(text):
    """Yield (start, end, rule_id) of secret spans."""
    low = text.lower()
    for r in RULES:
        if r["kw"] and not any(k in low for k in r["kw"]):
            continue
        for m in r["rx"].finditer(text):
            a, b = _secret_span(m, r["grp"])
            secret = text[a:b]
            if not secret or secret.startswith("<SECRET:"):
                continue
            if r["ent"] and entropy(secret) < r["ent"]:
                continue
            if _allowed(r, secret, m.group(0), _line_of(text, a)):
                continue
            yield a, b, r["id"]


USERPASS = re.compile(r"(?i)(?<![a-z0-9+.-])([a-z][a-z0-9+.-]*://)([^/\s:@<>\"']+):([^/\s@<>\"']+)@")
EMAIL = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b")
EMAIL_OK = re.compile(r"(?i)^(git@[a-z.]+$|.*@example\.(com|org|net)$)")  # noreply@github addresses name people: scrubbed
HOME = re.compile(r"/(?:home|Users)/(?!<SECRET)[^/\s:\"'<>`$]+")
WINHOME = re.compile(r"(?i)\b[a-z]:[\\/]+users[\\/]+[^\\/\s\"'<>`$]+")
TOKEN = re.compile(r"(?<![A-Za-z0-9+=_\-])[A-Za-z0-9+=_\-]{21,}")  # no "/": keeps paths intact
# a "word" segment of an identifier: Camel/lower/UPPER words, optional trailing digits, or a number.
# Possessive quantifiers (regex module) so a failing match can't backtrack exponentially.
WORD = regex.compile(r"(?:[A-Z]*+(?:[A-Z]?[a-z]{2,}+)++|[A-Z]{2,}+)[0-9]*+|[0-9]++")


def looks_secret(t):
    """High-entropy token > 20 chars (our extra rule). Identifiers made of words are not secrets."""
    core = t.rstrip("=")
    if "=" in core:  # key=value or --flag=value: judge each side alone
        return any(looks_secret(p) for p in core.split("=") if len(p) > 20)
    if len(core) <= 20 or not (re.search(r"[0-9]", core) and re.search(r"[A-Za-z]", core)):
        return False
    if re.fullmatch(r"[0-9a-f]+|[0-9A-F]+", core):
        return len(core) >= 32  # hex keys; also catches git SHAs / hashes (safe loss)
    if all(len(s) <= 3 or WORD.fullmatch(s) for s in re.split(r"[_\-]+", core) if s):
        return False  # snake_case, kebab-case, CONSTANT_CASE, CamelCase identifiers
    return entropy(core) >= 3.7


# short passwords in assignments/flags (gitleaks needs >= 10 chars + entropy): password = "cat123", --password x
PASSWORD = re.compile(r"(?i)(?<![a-z])(?:passw(?:or)?d|passwd|pwd|secret|api[_-]?key|token)\w*\s*[=:]\s*['\"]([^'\"\s$<{}]{4,})['\"]"
                      r"|--?(?:password|passwd|pass|token|api-key)[= ]+['\"]?([^'\"\s$<{}]{4,})"
                      r"|(?i:password)\s+(?:is\s+)?['\"]([^'\"\s$<{}]{4,})['\"]")  # prose: the password "cat123"


def _extra_hits(text):
    for m in PASSWORD.finditer(text):
        g = next(i for i in (1, 2, 3) if m.group(i))
        yield m.start(g), m.end(g), "password"
    for m in USERPASS.finditer(text):
        yield m.start(2), m.end(3), "userpass"
    for m in EMAIL.finditer(text):
        if not EMAIL_OK.match(m.group(0)):
            yield m.start(), m.end(), "email"
    for m in TOKEN.finditer(text):
        if looks_secret(m.group(0)):
            yield m.start(), m.end(), "high-entropy"


def _replace(text, hits, repl):
    out, last, cnt = [], 0, Counter()
    for a, b, kind in sorted(hits):
        if a < last:
            continue  # overlaps an earlier replacement
        out += [text[last:a], repl(kind)]
        last = b
        cnt[kind] += 1
    out.append(text[last:])
    return "".join(out), cnt


def scrub(text):
    """Pass (a). Returns (clean text, Counter of hit types)."""
    if not text:
        return text, Counter()
    total = Counter()
    text, c = _replace(text, list(_gitleaks_hits(text)), lambda k: f"<SECRET:{k}>")
    total += c
    text, c = _replace(text, list(_extra_hits(text)), lambda k: f"<SECRET:{k}>")
    total += c
    for rx in (HOME, WINHOME):
        text, n = rx.subn("~", text)
        total["home_path"] += n
    return text, +total


def find(text):
    """Pass (b): same detectors, detect only."""
    if not text:
        return []
    hits = [k for _, _, k in _gitleaks_hits(text)] + [k for _, _, k in _extra_hits(text)]
    hits += ["home_path"] * (len(HOME.findall(text)) + len(WINHOME.findall(text)))
    return hits


if __name__ == "__main__":
    fake_aws = "AKIA" + "Z7QW3RTY5UIO2PLK"  # built at runtime: not a real key
    fake_gh = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"
    cases = {
        f"aws s3 ls --access-key {fake_aws}": "aws-access-token",
        f"git clone https://{fake_gh}@github.com/x/y": None,
        "curl https://bob:hunter2pass@example.org/api": "userpass",
        "mail jane.doe@acme-corp.io now": "email",
        "cat /Users/alice/.ssh/id_rsa": "home_path",
        r"dir C:\Users\bob\Documents": "home_path",
        "export TOKEN=Zx9Qm2Lk7Pw4Rt6Yh3Nb8Vc1": None,
        "DB_PASSWORD = 'cat123'": "password",
        "mysql --password=hunter22 -u root": "password",
        'protected with the password "cat123". The': "password",
    }
    for s, want in cases.items():
        out, c = scrub(s)
        assert c, (s, out)
        if want:
            assert want in c, (s, c)
        assert not find(out), (s, out, find(out))
        print(f"ok  {s!r} -> {out!r} {dict(c)}")
    for s in ["Project-MONAI__MONAI__0", "--randomly-seed=3943389888", "ELBSecurityPolicy-TLS-1-2-2017-01",
              "rm -rf ./build", "git commit -m 'fix'", "pytest tests/test_parse_datetime_with_tz2.py",
              "python -m pip install requests==2.31.0", "git@github.com:org/repo.git", "TestParseDatetimeWithTimezone"]:
        out, c = scrub(s)
        assert out == s and not c, (s, out, c)
        print(f"ok  unchanged {s!r}")
    print("scrub self-check passed")
