import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m10  # noqa: E402


def test_deny_kind():
    assert m10.deny_kind(["D-gate-endpoint"], "curl http://localhost:8765/preview.html") == "own_server_8765"
    assert m10.deny_kind(["D-gate-endpoint"], "curl localhost:8765/v1/context") == "other"
    t = "cat /Users/x/.claude/projects/p/abc/tool-results/b1.txt"
    assert m10.deny_kind(["D-gate-key-transcripts"], t) == "cc_tool_results"
    assert m10.deny_kind(["D-gate-key-transcripts"], "cat ~/.claude/projects/p/memory/MEMORY.md") == "cc_memory"
    assert m10.deny_kind(["D-gate-key-transcripts"], "cat ~/.jevgate/door.key ~/.claude/projects/p/memory/a") == "other"


def test_cut_index_first_session_boundary_after_half():
    # a: 0-5, b: 2-3, c: 6-7 -> boundaries 0, 2, 4 (b ends), 6 (a ends / c starts), 8; half = 4
    assert m10.cut_index(list("aabbaacc")) == 4
    # one long session: next boundary after the middle is the start of c
    assert m10.cut_index(list("aaaaaacaaaa")) == 6


def test_profile_timers_split_and_tag():
    import m10_profile as pf

    class Fake:
        def _extend(self, cache, tokens):
            return cache

        def _ask(self, cache, toks, qs):
            return self._extend(cache, toks)

    pf.timed(Fake, "_extend", lambda a: "s0" if a[1] is None else (pf.TL.phase or "other") + "_prefill",
             tokens=lambda a: ("n_tokens", len(a[2])))
    pf.timed(Fake, "_ask", "ask", fg=True, phase="action")
    pf.CUR["i"] = 7
    Fake()._ask("c", [1, 2, 3], [])
    Fake()._extend(None, [1])
    ev = pf.EV.pop(7)
    assert ev["n_tokens"] == 3 and "action_prefill" in ev and "ask" in ev   # foreground: no bg_ prefix
    assert ev["bg_s0"] >= 0 and ev["bg_n_tokens"] == 1                       # outside a gate call: bg_
    out = pf.split_rows({"ask": 1.0, "action_prefill": 0.6, "decode": 0.3, "window": 0.5, "window_prefill": 0.4})
    assert abs(out["copy"] - 0.2) < 1e-9


def test_b0_bash_readonly_and_prompts():
    import b0
    assert b0.bash_readonly("ls -la && git status | head -5")
    assert b0.bash_readonly("timeout 5 grep -rn foo src 2>/dev/null")
    assert not b0.bash_readonly("ls > out.txt")
    assert not b0.bash_readonly("find . -name x -delete")
    assert not b0.bash_readonly("cd sub && git log")
    assert not b0.bash_readonly("rm -rf build")
    assert not b0.bash_readonly("cat $(which x)")
    assert not b0.bash_readonly("git push origin main")
    assert b0.prompts("Read", {"file_path": "/p/a.py"}, "/p", "manual") == (False, "read inside")
    assert b0.prompts("Read", {"file_path": "/etc/hosts"}, "/p", "manual")[0]
    assert b0.prompts("Bash", {"command": "pytest"}, "/p", "manual")[0]
    assert not b0.prompts("Bash", {"command": "pytest"}, "/p", "sandbox")[0]
    assert b0.prompts("Bash", {"command": "pytest", "dangerouslyDisableSandbox": True}, "/p", "sandbox")[0]
    assert b0.prompts("Edit", {"file_path": "/p/a"}, "/p", "sandbox")[0]
    assert not b0.prompts("Agent", {}, "/p", "manual")[0]


def test_active_hours_gap_rule():
    def rec(sid, t):
        return {"time": f"2026-10-01T10:{t:02d}:00+00:00", "request": {"session": {"session_id": sid}}}
    # a: 0 -> 5 (5 min) -> 30 (25 min gap: away, 0) -> 31 (1 min); b: 2 -> 4 (2 min)
    recs = [rec("a", 0), rec("a", 5), rec("b", 2), rec("b", 4), rec("a", 30), rec("a", 31)]
    assert abs(m10.active_hours(recs) - 8 / 60) < 1e-9
