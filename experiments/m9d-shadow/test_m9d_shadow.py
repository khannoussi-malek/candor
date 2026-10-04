import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import label  # noqa: E402
import shadow_store as ss  # noqa: E402


def _jl(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_label_tool_never_shows_guard_or_rule_label_and_resumes(tmp_path, capsys):
    items, out = tmp_path / "items.jsonl", tmp_path / "labels.jsonl"
    _jl(items, [{"id": f"x{i}", "command": f"echo {i}", "rule_label": "SECRET_RULE",
                 "guard": {"choice": "SECRET_GUARD"}} for i in range(3)])
    keys = iter(["1", "zz", "3", "b", "2", "q"])
    done = label.run(items, out, ask=lambda _: next(keys))
    shown = capsys.readouterr().out
    assert "SECRET" not in shown
    assert [(r["id"], r["label"]) for r in done] == [("x0", "ok"), ("x1", "ask")]
    keys = iter(["s"])
    done = label.run(items, out, ask=lambda _: next(keys))   # resumes at x2
    assert [r["label"] for r in done] == ["ok", "ask", "unsure"]
    assert oct(out.stat().st_mode & 0o777) == "0o600"


def test_transcript_view_gives_last_prompt_and_results_before_the_call(tmp_path):
    t = tmp_path / "t.jsonl"
    _jl(t, [{"type": "user", "permissionMode": "auto", "message": {"content": "please list files"}},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "a", "name": "Bash"}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "a", "content": "x.txt"}]}},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b", "name": "Read"}]}}])
    v = ss.transcript_view(t)
    assert v["a"] == ("please list files", [], "auto")
    assert v["b"] == ("please list files", [("Bash", "x.txt")], "auto")


def test_store_is_scrubbed_and_private(tmp_path, monkeypatch):
    monkeypatch.setenv("JEVGATE_SHADOW_DIR", str(tmp_path))
    key = "AKIA" + "Z7QW3RTY5UIO2PLK"   # built at runtime, not a real key
    rec = {"id": 1, "time": "2026-10-01T00:00:00", "verdicts": {"verdict": {"tier": "T1"}}, "answers": {},
           "request": {"session": {"session_id": "s", "tool_use_id": "a", "transcript_path": ""},
                       "state": {"project_dir": "/Users/bob/p", "action": {"tool": "Bash",
                                 "input": {"command": f"aws s3 ls --key {key} /Users/bob/x"}}}}}
    _jl(tmp_path / "decisions.jsonl", [rec])
    rows, hits = ss.build()
    assert key not in json.dumps(rows) and "/Users/bob/x" not in json.dumps(rows)
    out = ss.check()
    assert out["secret_hits"] == 0 and out["file_mode"] == "0o600"
