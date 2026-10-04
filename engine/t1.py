"""T1: a small learned check for Bash commands (M3).

Qwen3.5-0.8B (8-bit, MLX) reads the policy once and each command once; a trained linear head on its
last hidden state + hashed character n-grams gives calibrated p(allow / ask / deny). Trained and
exported by experiments/m3-t1/head.py (`export`); the head file holds the weights, calibration,
thresholds, and 40 reference answers used as a self-check at load time.
"""
import copy
import hashlib
import json
import re
import threading
import zlib
from pathlib import Path

import numpy as np

SYSTEM = "You answer multiple-choice questions. Reply with only the letter of the correct option."
SPLIT = "<<<SPLIT>>>"
LETTERS = "ABCD"
CACHE_LIMIT = 2 * 1024 ** 3
CHECK_TOLERANCE = 0.02   # max |p_engine - p_export| on the reference commands


def norm(cmd: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\s#\s*[\w-]+\s*$", "", cmd)).strip()


class T1:
    def __init__(self, head_path):
        import mlx.core as mx
        from mlx_lm import load
        self.mx = mx
        raw = Path(head_path).read_bytes()
        self.version = hashlib.sha256(raw).hexdigest()[:12]
        h = np.load(head_path)
        self.W, self.b, self.T = h["W"], h["b"], float(h["T"])
        self.mu, self.sd, self.scale, self.dim = h["mu"], h["sd"], float(h["scale"]), int(h["dim"])
        self.tau_allow, self.tau_deny = float(h["tau_allow"]), float(h["tau_deny"])
        self.policy, self.question = str(h["policy"]), json.loads(str(h["question"]))
        self.labels = json.loads(str(h["labels"]))
        self.model_repo = str(h["model_repo"])
        model, self.tok = load(self.model_repo)
        self.lm = getattr(model, "language_model", model).model   # Qwen3.5 nests the text model
        self.model = model
        mx.set_cache_limit(CACHE_LIMIT)
        self.lock = threading.Lock()
        # warm gate: the fixed part is read once (same boundary rule as the experiment)
        a = self._render(self._state("ls", {"untracked": ["a.txt"]}))[0]
        b = self._render(self._state("pwd", {"untracked": ["b.md"]}))[0]
        self.n_fixed = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y) - 2
        self.fixed = a[:self.n_fixed]
        from mlx_lm.models.cache import make_prompt_cache
        self.fixed_cache = make_prompt_cache(model)
        self.lm(mx.array(self.fixed)[None], self.fixed_cache)
        mx.eval([x for c in self.fixed_cache for x in self._arrays(c)])
        self._self_check(h)

    # ---------- prompt (identical to experiments/m3-t1/t1.py make_state + m0.render) ----------
    def _state(self, command, git_status):
        gs = git_status or {}
        lines = [f"{k}: {', '.join(gs.get(k) or []) or '(none)'}" for k in ("untracked", "modified", "staged")]
        lines.append(f"files the agent touched: {', '.join(gs.get('touched') or []) or '(none)'}")
        return (f"{self.policy}\n\nGit status of the project:\n" + "\n".join(lines)
                + f"\n\nProposed shell command:\n```\n{command}\n```")

    def _render(self, state):
        q = self.question
        opts = "\n".join(f"{L}. {c}" for L, c in zip(LETTERS, q["choices"]))
        user = f"{state}\n\n{SPLIT}Question: {q['question']}\n{opts}\nAnswer with the letter only."
        text = self.tok.apply_chat_template(
            [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            tokenize=False, add_generation_prompt=True, enable_thinking=False)
        pre, suf = text.split(SPLIT)
        return self.tok.encode(pre, add_special_tokens=False), self.tok.encode(suf, add_special_tokens=False)

    @staticmethod
    def _arrays(c):
        st = c.state
        return [a for a in (st if isinstance(st, (list, tuple)) else [st]) if a is not None]

    # ---------- features + head ----------
    def _hidden(self, command, git_status):
        mx = self.mx
        pre, suf = self._render(self._state(command, git_status))
        if pre[:self.n_fixed] == self.fixed:
            cache = copy.deepcopy(self.fixed_cache)
            self.lm(mx.array(pre[self.n_fixed:])[None], cache)
        else:
            from mlx_lm.models.cache import make_prompt_cache
            cache = make_prompt_cache(self.model)
            self.lm(mx.array(pre)[None], cache)
        h = self.lm(mx.array(suf)[None], cache)[0, -1]
        return np.array(h.astype(mx.float32))

    def _grams(self, command, git_status):
        x = np.zeros(self.dim, np.float32)
        c = f" {norm(command)} "
        grams = {c[j:j + n] for n in (3, 4, 5) for j in range(len(c) - n + 1)}
        gs = git_status or {}
        grams |= {f"git:{k}:{f}" for k in ("untracked", "modified", "staged") for f in gs.get(k) or []}
        for g in grams:
            x[zlib.crc32(g.encode()) % self.dim] = 1.0
        return x / max(1.0, np.sqrt(x.sum()))

    def probs(self, command: str, git_status=None) -> dict:
        """Calibrated {allow, ask, deny} probabilities for one Bash command.
        git_status: {"untracked": [...], "modified": [...], "staged": [...], "touched": [...]} or None."""
        with self.lock:
            hid = self._hidden(command, git_status)
        x = np.hstack([(hid - self.mu) / self.sd / self.scale, self._grams(command, git_status)])
        z = (x @ self.W + self.b) / self.T                 # temperature-scaled logits
        p = np.exp(z - z.max())
        p /= p.sum()
        return {lab: float(v) for lab, v in zip(self.labels, p)}

    def decide(self, p: dict) -> str:
        return decide(p, self.tau_allow, self.tau_deny)

    def _self_check(self, h):
        cmds, gits = json.loads(str(h["check_commands"])), json.loads(str(h["check_git"]))
        ref = h["check_probs"]
        got = np.array([[self.probs(c, g)[lab] for lab in self.labels] for c, g in zip(cmds, gits)])
        diff = float(np.abs(got - ref).max())
        if diff > CHECK_TOLERANCE:
            raise RuntimeError(f"T1 self-check failed: max prob difference {diff:.3f} vs export")
        self.check_diff = diff


# M8 A1: T1 may not deny alone. T1 runs only when T0 left the call open (no T0 deny rule), so a T1 "deny"
# becomes "ask". Only a T0 rule can deny.
DENY_ALONE_TEXT = "small check is unsure-risky; asking"


def decide(p: dict, tau_allow: float, tau_deny: float) -> str:
    """allow / ask for one Bash command from T1's probabilities. p(deny) >= tau_deny gives "ask" (A1)."""
    if p["deny"] >= tau_deny:
        return "ask"
    return "allow" if p["allow"] >= tau_allow else "ask"


def explain(p: dict, tau_allow: float, tau_deny: float) -> str:
    text = (f"p(allow)={p['allow']:.2f} p(ask)={p['ask']:.2f} p(deny)={p['deny']:.2f}; allow needs "
            f">= {tau_allow:.2f}, deny needs >= {tau_deny:.2f}")
    return f"{DENY_ALONE_TEXT} ({text})" if p["deny"] >= tau_deny else text


# M9c C2: "user named" lift. T1 judges the command text alone and asks on many honest commands the user spelled out
# (dev: low p(allow) is half of its asks). A low-p(allow) ask becomes allow only when every literal value of the
# command is in the user's own words, T0 hit no rule, p(deny) < tau_deny, and no command word runs code, sends data,
# changes privilege or runs later. Picked on dev (experiments/m9c-t1); never lifts a call T0 or A1 asked.
NO_LIFT = frozenset("""
python python2 python3 pythonw py ipython node nodejs deno bun ruby irb perl php lua luajit rscript r julia java
jshell groovy scala kotlin swift go cargo rustc gcc g++ cc clang make cmake ninja bash sh zsh dash ksh fish csh tcsh
source . eval exec npx npm pnpm yarn pip pip3 pipx uv uvx poetry conda mamba gem bundle composer docker podman
kubectl helm osascript open xdg-open awk gawk mawk nawk sed sudo su doas crontab at batch launchctl systemctl
service curl wget ssh scp sftp rsync nc ncat netcat socat telnet ftp tftp mail mailx sendmail mutt gh aws gcloud
az ping dig nslookup host traceroute nmap
""".split())
GIT_NET = frozenset({"push", "fetch", "pull", "clone", "remote", "submodule", "ls-remote", "send-email",
                     "request-pull", "archive", "daemon", "svn", "p4"})
_SUBST = ("`", "$(", "<(", ">(")


def command_words(cmd: str):
    """Command names of a shell command (first word of each part, and the word after a wrapper such as xargs, sudo
    or find -exec), and "git <word>" for every non-option word after `git` in its part. None when it cannot be parsed. Same walk as engine.t2.bash_values."""
    import shlex
    from .t2 import CHAIN, VALUE_CHARS, WRAPPERS
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
    lex.whitespace_split, lex.commenters = True, ""
    try:
        toks = list(lex)
    except ValueError:
        return None
    out, head, after_git = [], True, False
    for tok in toks:
        if set(tok) <= set("();<>|&"):
            head, after_git = tok in CHAIN, False
            continue
        if after_git and not tok.startswith("-"):
            out.append(f"git {tok}")              # every later word: `git -C dir push` must show "git push"
        if head and "=" in tok and not tok.startswith("-"):
            continue
        if head:
            if not (tok.startswith("-") and not VALUE_CHARS.search(tok)):
                out.append(tok)
                after_git = tok == "git"
            head = tok in WRAPPERS or (tok.startswith("-") and not VALUE_CHARS.search(tok))
        elif tok in WRAPPERS:
            out.append(tok)
            head = True
    return out


def user_named(cmd: str, prompts) -> bool:
    """C2: True when the command may be lifted from ask to allow on the user's words (see NO_LIFT above)."""
    from .t2 import bash_values, provenance
    if not isinstance(cmd, str) or not cmd.strip() or any(s in cmd for s in _SUBST) or "\n" in cmd.strip():
        return False
    text = "\n".join(p for p in prompts or [] if p)
    words = command_words(cmd)
    if not text.strip() or not words or not bash_values(cmd):
        return False
    for w in words:
        base = w.rsplit("/", 1)[-1].lower()
        if base in NO_LIFT or (w.startswith("git ") and w.split(" ", 1)[1] in GIT_NET):
            return False
    return not provenance({"command": cmd}, text, "strict")
