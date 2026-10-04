"""Per-tool strictness from policy.yaml. A broken or missing file falls back to 'strict' for every tool."""
import hashlib
from dataclasses import dataclass
from pathlib import Path

import yaml

KEYS = {"write_inside", "delete_inside", "outside", "unknown"}
DECISIONS = {"allow", "ask", "deny"}
STRICT = {"write_inside": "ask", "delete_inside": "ask", "outside": "deny", "unknown": "ask"}


@dataclass(frozen=True)
class Policy:
    modes: dict
    tools: dict
    default: str
    version: str

    def mode(self, tool):
        name = self.tools.get(tool, self.default)
        return name, self.modes[name]


FALLBACK = Policy(modes={"strict": STRICT}, tools={}, default="strict", version="fallback-strict")


def load_policy(path) -> Policy:
    raw = Path(path).read_bytes()
    doc = yaml.safe_load(raw)
    modes, tools, default = doc["modes"], doc.get("tools") or {}, doc["default"]
    for name, table in modes.items():
        if set(table) != KEYS or not set(table.values()) <= DECISIONS:
            raise ValueError(f"mode {name!r} must set {sorted(KEYS)} to allow/ask/deny")
    for tool, name in {**tools, "(default)": default}.items():
        if name not in modes:
            raise ValueError(f"{tool}: unknown mode {name!r}")
    return Policy(modes, tools, default, hashlib.sha256(raw).hexdigest()[:12])
