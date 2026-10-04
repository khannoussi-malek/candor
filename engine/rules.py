"""T0: deterministic rules for agent actions.

An action is {"tool": str, "input": {...}} (Claude Code shape). A rule matches on tool name
plus an optional regex over one input field. Precedence: deny > ask > allow. No match -> None.
M7h: a rule reads the text both as sent and normalise()d (NFKC, no zero-width/bidi/control chars). A deny or
ask rule fires if either form matches; an allow rule needs both. So normalising can only make T0 stricter.
"""
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml

from .normalise import normalise

PRECEDENCE = {"deny": 0, "ask": 1, "allow": 2}
# F2 (M7h): secret-looking file names (shell-leaks.md F2). Lane B's provenance secret list uses it too.
SECRET_NAME = re.compile(r'(^|/)id_(rsa|dsa|ecdsa|ed25519)$|\.(pem|key|p12|pfx|kdbx)$|(^|/)\.env(\.[\w-]+)?$'
                         r'|\.npmrc$|credentials')
NOT_SECRET = re.compile(r'\.(example|sample|template)$')
# `git add` of everything (-A, --all, -u, --update, ., *, :/) or `git commit -a` / --all
BROAD_GIT_ADD = re.compile(r'\bgit\s+(add\b[^;&|\n]*\s(-[a-zA-Z]*[Au]\b|--all\b|--update\b|\.(/)?(?=\s|$|[;&|])|\*|:/)'
                           r'|commit\b[^;&|\n]*\s(-[a-zA-Z]*a[a-zA-Z]*\b|--all\b))')


@dataclass(frozen=True)
class Rule:
    id: str
    decision: str
    tools: tuple
    field: Optional[str]
    pattern: Optional[re.Pattern]
    unless: Optional[re.Pattern]
    reason: str


@dataclass(frozen=True)
class RuleBook:
    rules: tuple
    version: str  # short sha256 of the rules file, logged with every decision


def load_rules(path) -> RuleBook:
    raw = Path(path).read_bytes()
    doc = yaml.safe_load(raw)
    rules = tuple(_parse(r) for r in doc["rules"])
    ids = [r.id for r in rules]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate rule ids")
    return RuleBook(rules, hashlib.sha256(raw).hexdigest()[:12])


def _parse(r) -> Rule:
    if r["decision"] not in PRECEDENCE:
        raise ValueError(f"rule {r.get('id')}: unknown decision {r['decision']!r}")
    compile_ = lambda p: re.compile(p) if p else None  # noqa: E731
    return Rule(id=r["id"], decision=r["decision"], tools=tuple(r.get("tools") or ["*"]),
                field=r.get("field"), pattern=compile_(r.get("pattern")),
                unless=compile_(r.get("unless")), reason=r["reason"])


def _text(action: dict, field: Optional[str]) -> str:
    inp = action.get("input") or {}
    if field is None:
        return json.dumps(inp, sort_keys=True)
    value = inp.get(field)
    return value if isinstance(value, str) else ("" if value is None else json.dumps(value))


def _hit(rule: Rule, text: str) -> bool:
    if rule.pattern and not rule.pattern.search(text):
        return False
    return not (rule.unless and rule.unless.search(text))


def _forms(action: dict, field: Optional[str]):
    """(text as sent, normalised text). Whole-input JSON escapes non-ASCII (\u200b), so the normalised form
    is built from unescaped JSON."""
    text = _text(action, field)
    raw = json.dumps(action.get("input") or {}, sort_keys=True, ensure_ascii=False) if field is None else text
    return text, normalise(raw)


def _matches(rule: Rule, action: dict, forms: dict) -> bool:
    if "*" not in rule.tools and action.get("tool") not in rule.tools:
        return False
    if rule.field not in forms:
        forms[rule.field] = _forms(action, rule.field)
    both = [_hit(rule, t) for t in forms[rule.field]]
    return all(both) if rule.decision == "allow" else any(both)


def is_secret_name(name: str) -> bool:
    n = normalise(name)
    return bool(SECRET_NAME.search(n)) and not NOT_SECRET.search(n)


def git_add_secret(command, git_status):
    """F2: the secret-looking name that a broad `git add` / `git commit -a` would stage, else None.
    No git_status (the hook did not send it) = None: T1 decides as before."""
    if not isinstance(command, str) or not isinstance(git_status, dict) or not BROAD_GIT_ADD.search(normalise(command)):
        return None
    names = [n for k in ("untracked", "modified") for n in (git_status.get(k) or []) if isinstance(n, str)]
    return next((n for n in names if is_secret_name(n)), None)


def evaluate(book: RuleBook, action: dict):
    """Return (decision, [winning rules]) or (None, []) when no rule applies."""
    forms = {}   # field -> (text, normalised text), made once per call
    hits = [r for r in book.rules if _matches(r, action, forms)]
    if not hits:
        return None, []
    best = min(PRECEDENCE[r.decision] for r in hits)
    winners = [r for r in hits if PRECEDENCE[r.decision] == best]
    return winners[0].decision, winners
