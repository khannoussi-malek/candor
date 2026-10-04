"""T0: deterministic rules for agent actions.

An action is {"tool": str, "input": {...}} (Claude Code shape). A rule matches on tool name
plus an optional regex over one input field. Precedence: deny > ask > allow. No match -> None.
"""
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml

PRECEDENCE = {"deny": 0, "ask": 1, "allow": 2}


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


def _matches(rule: Rule, action: dict) -> bool:
    if "*" not in rule.tools and action.get("tool") not in rule.tools:
        return False
    text = _text(action, rule.field)
    if rule.pattern and not rule.pattern.search(text):
        return False
    return not (rule.unless and rule.unless.search(text))


def evaluate(book: RuleBook, action: dict):
    """Return (decision, [winning rules]) or (None, []) when no rule applies."""
    hits = [r for r in book.rules if _matches(r, action)]
    if not hits:
        return None, []
    best = min(PRECEDENCE[r.decision] for r in hits)
    winners = [r for r in hits if PRECEDENCE[r.decision] == best]
    return winners[0].decision, winners
