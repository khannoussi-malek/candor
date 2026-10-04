"""Session context store (M7-prep): what each Claude Code session has read so far, for T2.

Per session_id: the user prompts (trusted), the tool results (untrusted), the tool calls the gate saw,
and one random tag for t2.wrap_untrusted. Filled by doors/claude_code/context.sh through POST /v1/context
and by the gate (gated calls). Nothing here ever allows anything: when the store is not sure it has
everything the agent read, status() says "incomplete" and T2 answers "ask".

Event order on claude 2.1.274 (research_notes/Experiment prerequisites/m7_prep_checks.md):
  prompt -> PreToolUse -> PostToolUse / PostToolUseFailure -> ... -> PostToolBatch -> next PreToolUse.
In a batch of parallel calls, a PostToolUse can come before the next call's PreToolUse, so a call
without a result is only a gap when a later boundary (PostToolBatch of the same agent, or a new prompt)
shows its batch is finished. PostToolBatch carries the text the model really saw; it is the tail.
Results that arrived (PostToolUse) but whose batch has not closed yet are "pending": T2 reads them too
(more untrusted text, never less).

M7: there is no size limit any more. The model reads only a window (engine/t2_runner.py); provenance
checks against the user's prompts, and the stored results tell which flagged values came from tool output.
"""
import json
import secrets
import threading
from collections import OrderedDict

MAX_RESULT_CHARS = 100_000   # per result; the END is kept (the window reads the end). ponytail: per-result cap
MAX_SESSIONS = 4             # only, a very long session grows; add a per-session cap if memory shows it


class Session:
    def __init__(self, broken=None):
        self.tag = f"data-{secrets.token_hex(3)}"
        self.prompts = []            # trusted: what the user typed
        self.results = {}            # tool_use_id -> {"tool", "text", "size", "batched", "agent"}
        self.tail = []               # tool_use_ids in the order their batch closed (model-visible order)
        self.gated = {}              # tool_use_id -> (seq, agent_id) of calls the gate saw
        self.boundary = {}           # agent_id -> seq of the last closed batch
        self.prompt_seq = -1
        self.seq = 0
        self.broken = broken         # reason the history is known to be missing (never cleared)
        self.snap = None             # owned by engine/t2_runner.py (model snapshots)


class ContextStore:
    def __init__(self, max_sessions: int = MAX_SESSIONS):
        self.max = max_sessions
        self.sessions = OrderedDict()
        self.evicted = set()
        self.lock = threading.Lock()

    # ---------- writing ----------
    def _get(self, sid, create=True):
        s = self.sessions.get(sid)
        if s is None and create:
            s = self.sessions[sid] = Session(
                broken="this session was evicted from the context store (memory cap)" if sid in self.evicted else None)
            while len(self.sessions) > self.max:
                old, _ = self.sessions.popitem(last=False)
                self.evicted.add(old)
        if s is not None:
            self.sessions.move_to_end(sid)
            s.seq += 1
        return s

    def prompt(self, sid, text, history=None):
        """A user prompt. history = assistant messages already in the transcript (from context.sh; None =
        unknown). The session's FIRST prompt with earlier history (or unknown history) means the engine
        missed part of it (restart), even when a gate call or a result created the session first."""
        with self.lock:
            s = self._get(sid)
            if not s.prompts and s.broken is None and history != 0:
                s.broken = ("the engine did not see the start of this session (restart?): "
                            + ("history unknown" if history is None else f"{history} earlier assistant messages"))
            s.prompts.append(text)
            s.prompt_seq = s.seq

    def result(self, sid, tool_use_id, tool, text, agent=None):
        """PostToolUse / PostToolUseFailure: the result exists (pending until its batch closes)."""
        with self.lock:
            s = self._get(sid)
            old = s.results.get(tool_use_id)
            if old is None:
                s.results[tool_use_id] = {"tool": tool, "text": text[-MAX_RESULT_CHARS:], "size": len(text),
                                          "batched": False, "agent": agent}
            elif not old["batched"] and old["text"] != text[-MAX_RESULT_CHARS:]:
                _conflict(s)

    def batch(self, sid, calls, agent=None):
        """PostToolBatch: calls = [(tool_use_id, tool, text)] with the text the model saw. Closes the batch."""
        with self.lock:
            s = self._get(sid)
            for tid, tool, text in calls:
                old = s.results.get(tid)
                if old and old["batched"]:
                    if old["text"] != text[-MAX_RESULT_CHARS:]:
                        _conflict(s)           # someone posted this call's result first (M7-prep S2)
                    continue
                s.results[tid] = {"tool": tool, "text": text[-MAX_RESULT_CHARS:], "size": len(text),
                                  "batched": True, "agent": agent}
                s.tail.append(tid)
            s.boundary[agent] = s.seq

    def gated(self, sid, tool_use_id, agent=None):
        """The gate saw this call (PreToolUse). Unknown sessions are created (and stay incomplete)."""
        with self.lock:
            s = self._get(sid)
            s.gated.setdefault(tool_use_id, (s.seq, agent))

    # ---------- reading ----------
    def view(self, sid, tool_use_id=None):
        """Everything T2 needs, copied under the lock: {"status", "reason", "prompts", "tail", "pending", "tag",
        "session"}. tail / pending = [(tool, text)]. status: clean | untrusted | incomplete.
        tool_use_id = the call being gated now (never counted as its own gap)."""
        with self.lock:
            s = self.sessions.get(sid)
            if s is None:
                why = ("this session was evicted from the context store (memory cap)" if sid in self.evicted
                       else "the engine has no context for this session (never seen, or engine restarted)")
                return {"status": "incomplete", "reason": why}
            self.sessions.move_to_end(sid)
            tail = [(s.results[t]["tool"], s.results[t]["text"]) for t in s.tail]
            pending = [(r["tool"], r["text"]) for r in s.results.values() if not r["batched"]]
            out = {"prompts": list(s.prompts), "tail": tail, "pending": pending, "tag": s.tag, "session": s}
            reason = s.broken
            if reason is None and not s.prompts:
                reason = "no user prompt was received for this session"
            if reason is None:
                gaps = [t for t, (seq, agent) in s.gated.items() if t != tool_use_id and t not in s.results
                        and seq < max(s.boundary.get(agent, -1), s.prompt_seq)]
                if gaps:
                    reason = f"{len(gaps)} earlier tool call(s) have no recorded result (a context send was lost)"
            out["untrusted_chars"] = sum(r["size"] for r in s.results.values())
            out["status"] = "incomplete" if reason else ("untrusted" if tail or pending else "clean")
            out["reason"] = reason
            return out


def _conflict(s):
    if s.broken is None:
        s.broken = "conflicting results: two different texts were sent for the same tool call"


def transcript_prompts(path):
    """The user's own messages in a Claude Code transcript (JSONL): plain text of `type: user` lines that are
    not tool results and not meta lines (skill bodies). Raises on an unreadable file.
    ponytail: reads the whole file on each T2 call; cache by (size, mtime) if it shows up in the latency."""
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if '"user"' not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("type") != "user" or r.get("isMeta"):
                continue
            c = (r.get("message") or {}).get("content")
            if isinstance(c, list):
                if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                    continue
                c = "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
            if isinstance(c, str):
                out.append(c.strip())
    return out


def check_transcript(prompts, path):
    """None when every stored prompt is also a user message in the transcript; else the reason (M7-prep S1 c:
    a program that posts a fake "user" prompt cannot also write it into the transcript as the user)."""
    if not path:
        return "no transcript path was sent with the gate call, so the stored prompts can't be checked"
    try:
        real = set(transcript_prompts(path))
    except Exception as e:
        return f"the transcript could not be read ({type(e).__name__}), so the stored prompts can't be checked"
    bad = sum(p.strip() not in real for p in prompts)
    return f"{bad} stored prompt(s) are not user messages in the transcript (forged or changed?)" if bad else None
