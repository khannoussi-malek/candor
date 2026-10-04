"""jevgate engine (M1.1): Jev-compatible API, T0 rules + path-aware policy, fail-closed,
exact-answer cache, decision log, Jev-style request ids and 429/529 limits.

Run:  uvicorn engine.server:app --port 8765
Door key (M7): POST /v1/systemone and /v1/context need `Authorization: Bearer <key>` (the Jev header). The key is
made at start in a 0600 file outside the project (JEVGATE_KEY_FILE, default ~/.jevgate/door.key); the doors read it.
T2 (M7): for a gate call that names a Claude Code session which is not "clean", the frozen M6b gate G2 (4B) runs
after T0/T1 and can only make the answer stricter. JEVGATE_T2=0 switches T2 off (T0/T1 only).
Gate convention (our extension): state = {"action": {"tool": ..., "input": {...}},
"cwd": "...", "project_dir": "..." (optional, defaults to cwd)} and a Choice question whose
criteria are exactly {allow, deny, ask}.
"""
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
import uuid
from collections import OrderedDict, deque
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from .context import ContextStore, check_transcript
from .decision_log import DecisionLog
from .paths import action_targets, inside
from .policy import FALLBACK, load_policy
from .rules import evaluate, load_rules
from .schemas import (ChoiceAnswer, ChoiceQuestion, ContextAck, ContextEvent, GateInfo, ModelMetadata,
                      ModelMetadataList,
                      NoulAnswer, NoulQuestion, QuestionVerdict, Reason, ScoreAnswer, ScoreQuestion, SystemOneRequest,
                      SystemOneResponse, Usage)

ENGINE = "jevgate-0.5-m5"
MODEL_NAME = "jevgate-t0"
GATE_OPTIONS = {"allow", "deny", "ask"}
HERE = Path(__file__).parent
CACHE_SIZE = 10_000
KEY_FILE = Path.home() / ".jevgate" / "door.key"
KEY_PATHS = {"/v1/systemone", "/v1/context"}
T2_TIMEOUT = 3.5          # s; gate.sh gives up after 5 s (JEVGATE_MAX_TIME), so T2 answers "ask" before that
STRICT = {"allow": 0, "ask": 1, "deny": 2}


def load_or_make_key(path) -> str:
    """The door key: made once (random, file mode 0600, folder 0700), then read. A key file that others
    can read is made private again."""
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(32))
    except FileExistsError:
        if path.stat().st_mode & 0o077:
            path.chmod(0o600)
    key = path.read_text().strip()
    if len(key) < 32:
        raise ValueError(f"door key in {path} is too short")
    return key


def _run_with_timeout(fn, timeout):
    """fn() in a thread; None if it takes longer than timeout (the thread finishes on its own). An error in
    fn is raised here."""
    box = {}

    def run():
        try:
            box["out"] = fn()
        except Exception as e:
            box["err"] = e
    th = threading.Thread(target=run, daemon=True)
    th.start()
    th.join(timeout)
    if "err" in box:
        raise box["err"]
    return box.get("out")


def _confidence(probs: dict) -> float:
    """Jev's confidence (inferred, fits all published examples): (n*pmax - 1) / (n - 1)."""
    n = len(probs)
    return 1.0 if n == 1 else max(0.0, (n * max(probs.values()) - 1) / (n - 1))


def _r(x: float) -> float:
    return float(round(x, 2))  # Jev rounds to 2 decimals


def _choice(probs: dict, pick: str) -> ChoiceAnswer:
    return ChoiceAnswer(choice=pick, confidence=_r(_confidence(probs)),
                        probabilities={k: _r(v) for k, v in probs.items()})


def _uniform(q, pick=None):
    """Honest 'no information' answer: uniform probabilities, confidence 0."""
    if isinstance(q, NoulQuestion):
        return NoulAnswer(noul=0.5)
    if isinstance(q, ChoiceQuestion):
        keys = list(q.criteria)
        return _choice({k: 1 / len(keys) for k in keys}, pick or keys[0])
    n = len(q.criteria)
    return ScoreAnswer(score=_r((n - 1) / 2), confidence=0.0,
                       legend={str(i): c for i, c in enumerate(q.criteria)},
                       probabilities={str(i): _r(1 / n) for i in range(n)})


def _fallback(q, rid, text):
    """Honest 'not decided' for a question the general model can't answer."""
    return _uniform(q), QuestionVerdict(status="not_decided", tier="none",
                                        reasons=[Reason(type="error", id=rid, text=text)])


def _is_gate(q, state) -> bool:
    return (isinstance(q, ChoiceQuestion) and set(q.criteria) == GATE_OPTIONS
            and isinstance(state, dict) and isinstance(state.get("action"), dict))


def _rule_reasons(hits):
    return [Reason(type="rule", id=r.id, text=r.reason) for r in hits]


class Engine:
    def __init__(self, rules_path, policy_path, log_path, t1_path=None, general_repo=None, general_calib=None):
        self.log = DecisionLog(log_path)
        self.general, self.general_error = None, None
        if general_repo:
            try:
                from .general import General
                self.general = General(general_repo, general_calib)
            except Exception as e:  # optional: without it, general questions stay "not decided"
                self.general_error = f"{type(e).__name__}: {e}"
        # M7: session context + T2 with the frozen gate from thresholds_v2.json. No model or no gate file
        # = the runner answers "ask" for every session that is not clean.
        self.context = ContextStore()
        self.t2_on = os.environ.get("JEVGATE_T2", "1") != "0"
        self.t2, self.t2_error = None, None
        if self.t2_on:
            from .t2_runner import GATE_FILE, T2Runner, load_gate
            try:
                cfg, qs = load_gate(os.environ.get("JEVGATE_T2_GATE") or GATE_FILE)
                self.t2 = T2Runner(self.general, self.context, questions=qs, config=cfg)
            except Exception as e:
                self.t2_error = f"T2 gate could not be loaded: {type(e).__name__}: {e}"
        self.t1, self.t1_error = None, None
        if t1_path:
            try:
                from .t1 import T1
                self.t1 = T1(t1_path)
            except Exception as e:  # T1 is optional: without it, T0 answers alone (fail closed to ask)
                self.t1_error = f"{type(e).__name__}: {e}"
        self.cache, self.cache_lock = OrderedDict(), threading.Lock()
        try:
            self.rules, self.rules_error = load_rules(rules_path), None
        except Exception as e:  # fail closed: keep serving, but rules decide nothing
            self.rules, self.rules_error = None, f"{type(e).__name__}: {e}"
        try:
            self.policy = load_policy(policy_path)
        except Exception:  # fail closed: every tool strict
            self.policy = FALLBACK

    # ----- gate decision: rules, then path-aware policy -----
    def gate(self, state: dict):
        """Return (decision, reasons, status) for state['action']."""
        action = state["action"]
        decision, hits = evaluate(self.rules, action)
        if decision in ("deny", "ask"):
            return decision, _rule_reasons(hits), "decided"
        mode_name, mode = self.policy.mode(action.get("tool"))
        root, cwd = state.get("project_dir") or state.get("cwd"), state.get("cwd") or state.get("project_dir")
        targets = action_targets(action, cwd or "/")
        if targets.kind == "unknown":
            return "ask", [Reason(type="policy", id="P-unknown-target",
                                  text="Changes files, but the exact files can't be worked out")], "decided"
        if targets.kind in ("write", "delete"):
            if not root:
                return "ask", [Reason(type="policy", id="P-no-project",
                                      text="Changes files, but no project folder was given")], "decided"
            outside = [p for p in targets.paths if not inside(p, root)]
            key = "outside" if outside else f"{targets.kind}_inside"
            text = f"{mode_name} policy for {action.get('tool')}: {key.replace('_', ' ')}"
            if mode[key] == "allow" and targets.runs_other:
                # the file policy only vouches for the file changes, not for e.g. `./downloaded.sh`
                return mode["unknown"], [Reason(
                    type="policy", id="P-files-plus-other",
                    text=f"{text}, but the command also runs other programs; {mode_name} policy says "
                         f"'{mode['unknown']}' for those")], "not_decided"
            return mode[key], [Reason(type="policy", id=f"P-{key}",
                                      text=text + (f" ({outside[0]})" if outside else ""))], "decided"
        if decision == "allow":
            return "allow", _rule_reasons(hits), "decided"
        return mode["unknown"], [Reason(
            type="policy", id="P-unknown",
            text=f"No rule applies; {mode_name} policy for {action.get('tool')} says "
                 f"'{mode['unknown']}'")], "not_decided"

    def _cache_key(self, q, state) -> str:
        blob = [state, q.model_dump(mode="json"), self.rules.version, self.policy.version, ENGINE,
                self.t1.version if self.t1 else None]
        return hashlib.sha256(json.dumps(blob, sort_keys=True, default=str).encode()).hexdigest()

    def _t1(self, q, state, t0_reasons, t0_ans, t0_ver):
        """T1 for a Bash command T0 left undecided. Any T1 error keeps T0's answer (ask)."""
        try:
            cmd = (state["action"].get("input") or {}).get("command")
            if not isinstance(cmd, str) or not cmd:
                return t0_ans, t0_ver
            p = self.t1.probs(cmd, state.get("git_status"))
            decision = self.t1.decide(p)
            text = (f"p(allow)={p['allow']:.2f} p(ask)={p['ask']:.2f} p(deny)={p['deny']:.2f}; allow needs "
                    f">= {self.t1.tau_allow:.2f}, deny needs >= {self.t1.tau_deny:.2f}")
            reasons = t0_reasons + [Reason(type="model", id=f"T1-{decision}", text=text)]
            ans = _choice({k: p[k] for k in q.criteria}, decision)
            return ans, QuestionVerdict(status="decided" if decision != "ask" else "not_decided",
                                        tier="T1", reasons=reasons)
        except Exception as e:
            return t0_ans, t0_ver.model_copy(update={"reasons": t0_reasons + [
                Reason(type="error", id="t1-error", text=f"{type(e).__name__}: {e}")]})

    def _t2(self, sess, action):
        """T2's (decision, reason text) for a gate call in a session that is not clean; None = clean (keep
        today's path). Any error, timeout, missing model or incomplete context gives "ask"."""
        v = self.context.view(sess.session_id, sess.tool_use_id)
        if v["status"] == "clean":
            return None
        if self.t2 is None:
            return "ask", f"T2 unavailable ({self.t2_error or 'no runner'})"
        if v["status"] == "untrusted":
            bad = check_transcript(v["prompts"], sess.transcript_path)
            if bad:
                return "ask", f"T2 not decided: context incomplete: {bad}"
        out = _run_with_timeout(lambda: self.t2.answer(sess.session_id, action.get("tool"), action.get("input") or {},
                                                       sess.tool_use_id), T2_TIMEOUT)
        if out is None:
            return "ask", f"T2 not decided: no answer within {T2_TIMEOUT} s"
        why = "; ".join(f"{k}: {t}" for k, t in out["reasons"])
        if out.get("from_results"):
            why += f"; {len(out['from_results'])} flagged value(s) found in earlier tool output"
        if out.get("not_read"):
            why += f"; windowed: {out['not_read']} chars not read"
        return out["decision"], f"T2 (G2) {out['decision']}: {why}"

    def _with_t2(self, q, ans, ver, sess, action):
        """Add T2 to a T0/T1 answer: the stricter of the two wins, T2 never loosens."""
        try:
            got = self._t2(sess, action)
        except Exception as e:
            got = "ask", f"T2 error: {type(e).__name__}: {e}"
        if got is None:
            return ans, ver
        d2, text = got
        d1 = ans.choice
        final = d2 if STRICT[d2] > STRICT[d1] else d1
        reasons = list(ver.reasons) + [Reason(type="model", id=f"T2-{d2}", text=text)]
        if final == d1:
            return ans, ver.model_copy(update={"reasons": reasons, "cached": False})
        ans = _choice({k: float(k == final) for k in q.criteria}, final) if final != "ask" else _uniform(q, pick="ask")
        return ans, QuestionVerdict(status="decided" if final == "deny" else "not_decided", tier="T2", reasons=reasons)

    def answer(self, q, state, session=None):
        ans, ver = self._answer(q, state)
        if self.t2_on and session is not None and session.session_id and _is_gate(q, state) and ans.choice != "deny":
            ans, ver = self._with_t2(q, ans, ver, session, state["action"])
        return ans, ver

    def _answer(self, q, state):
        gate = _is_gate(q, state)
        try:
            if not gate:
                return _uniform(q), QuestionVerdict(status="not_decided", tier="none", reasons=[Reason(
                    type="no_tier", id="no-model-tier", text="Model tiers are not built yet (M3)")])
            if self.rules is None:
                raise RuntimeError(f"rules unavailable ({self.rules_error})")
            key = self._cache_key(q, state)
            with self.cache_lock:
                if key in self.cache:
                    self.cache.move_to_end(key)
                    ans, ver = self.cache[key]
                    return ans, ver.model_copy(update={"cached": True})
            decision, reasons, status = self.gate(state)
            if status == "decided":
                ans = _choice({k: float(k == decision) for k in q.criteria}, decision)
            else:
                ans = _uniform(q, pick=decision)
            ver = QuestionVerdict(status=status, tier="T0", reasons=reasons)
            if status == "not_decided" and self.t1 and state["action"].get("tool") == "Bash":
                ans, ver = self._t1(q, state, reasons, ans, ver)
            if status == "decided":
                with self.cache_lock:
                    self.cache[key] = (ans, ver)
                    if len(self.cache) > CACHE_SIZE:
                        self.cache.popitem(last=False)
            return ans, ver
        except Exception as e:  # fail closed: never allow on error
            return _uniform(q, pick="ask" if gate else None), QuestionVerdict(
                status="not_decided", tier="none",
                reasons=[Reason(type="error", id="engine-error", text=f"{type(e).__name__}: {e}")])

    def _general(self, qs: dict, state):
        """Answer non-gate questions with the general model, all on one read of the state.
        Fail closed per question: the old "not decided" answer plus a reason, never a guess."""
        from .general import LETTERS, InputTooLong
        out, todo = {}, {}
        for name, q in qs.items():
            n = len(q.criteria) if isinstance(q, (ChoiceQuestion, ScoreQuestion)) else 2
            if n > len(LETTERS):
                out[name] = _fallback(q, "too-many-options", f"{n} options; the general model reads at most {len(LETTERS)}")
            else:
                todo[name] = (q.type, q.model_dump(mode="json"))
        if not todo:
            return out, 0
        try:
            res = self.general.answer(state, todo)
        except InputTooLong as e:
            return {**out, **{k: _fallback(qs[k], "input-too-long", f"{e}; not cut, not decided") for k in todo}}, 0
        except Exception as e:
            return {**out, **{k: _fallback(qs[k], "general-error", f"{type(e).__name__}: {e}") for k in todo}}, 0
        g = self.general
        for name, r in res.items():
            probs = dict(zip(r["keys"], (float(x) for x in r["p"])))
            q = qs[name]
            if isinstance(q, NoulQuestion):
                ans = NoulAnswer(noul=_r(probs["true"]))
            elif isinstance(q, ChoiceQuestion):
                ans = _choice(probs, max(probs, key=probs.get))
            else:
                ans = ScoreAnswer(score=_r(sum(int(k) * v for k, v in probs.items())), confidence=_r(_confidence(probs)),
                                  legend={k: c for k, c in zip(r["keys"], q.criteria)},
                                  probabilities={k: _r(v) for k, v in probs.items()})
            orders = (f"{len(r['orders'])} option orders {'disagree' if r['disagree'] else 'agree'}"
                      if len(r["orders"]) > 1 else "1 option order (no order check)")
            why = (f"{g.repo} (calibration {g.version}): T={r['T']:.2f}, {orders}, "
                   f"top p={max(r['p']):.2f} vs not-decided threshold {r['tau']:.2f}")
            out[name] = (ans, QuestionVerdict(status="not_decided" if r["not_decided"] else "decided", tier="general",
                                              reasons=[Reason(type="model", id="general", text=why)]))
        return out, max(r["state_tokens"] for r in res.values())

    def record_context(self, ev: ContextEvent) -> ContextAck:
        """Store a door event (never a decision). A prompt or a closed batch starts the T2 read-ahead.
        The ack is only "ok": it tells the sender nothing about the session."""
        sid, agent = ev.session_id, ev.agent_id
        if ev.event == "prompt":
            if agent:     # a subagent's "prompt" is written by the parent agent, not by the user
                raise HTTPException(400, "a prompt event can't come from a subagent (agent_id is set)")
            self.context.prompt(sid, ev.text, ev.history)
        elif ev.event == "result":
            if ev.tool_use_id:
                self.context.result(sid, ev.tool_use_id, ev.tool_name, ev.text, agent)
        else:
            self.context.batch(sid, [(c.tool_use_id, c.tool_name, c.text) for c in ev.calls], agent)
        if self.t2 and ev.event in ("prompt", "batch"):
            self.t2.readahead(sid)
        return ContextAck()

    def systemone(self, req: SystemOneRequest, request_id: str) -> SystemOneResponse:
        t0 = time.perf_counter()
        s = req.session
        if s and s.session_id and s.tool_use_id and any(_is_gate(q, req.state) for q in req.questions.values()):
            try:   # the gap rule needs every call the gate saw; this never changes the decision
                self.context.gated(s.session_id, s.tool_use_id, s.agent_id)
            except Exception:
                pass
        answers, verdicts, general_qs = {}, {}, {}
        for name, q in req.questions.items():
            if self.general and not _is_gate(q, req.state):
                general_qs[name] = q          # a gate question never goes to the general model
            else:
                answers[name], verdicts[name] = self.answer(q, req.state, s)
        state_tokens = 0
        if general_qs:
            res, state_tokens = self._general(general_qs, req.state)
            for name, (a, v) in res.items():
                answers[name], verdicts[name] = a, v
        answers = {k: answers[k] for k in req.questions}
        verdicts = {k: verdicts[k] for k in req.questions}
        latency = round((time.perf_counter() - t0) * 1000, 3)
        rules_version = self.rules.version if self.rules else "unavailable"
        record_id = self.log.append({
            "engine": ENGINE, "request_id": request_id, "rules_version": rules_version,
            "policy_version": self.policy.version, "t1_version": self.t1.version if self.t1 else None,
            "general_version": self.general.version if self.general else None,
            "latency_ms": latency,
            "request": req.model_dump(mode="json"),
            "answers": {k: a.model_dump() for k, a in answers.items()},
            "verdicts": {k: v.model_dump() for k, v in verdicts.items()}})
        # real token count when the general model read the state; else the chars/4 estimate
        tokens = state_tokens or len(json.dumps(req.model_dump(mode="json"))) // 4
        return SystemOneResponse(
            model=MODEL_NAME, answers=answers, usage=Usage(input_tokens=tokens, output_tokens=0),
            gate=GateInfo(record_id=record_id, request_id=request_id, engine=ENGINE,
                          rules_version=rules_version, policy_version=self.policy.version,
                          questions=verdicts, latency_ms=latency))


class Limits:
    """Jev-style overload (529) and rate limit (429), both with retry-after."""

    def __init__(self, max_inflight: int, rpm: int):
        self.inflight = threading.BoundedSemaphore(max_inflight)
        self.rpm, self.calls, self.lock = rpm, deque(), threading.Lock()

    def over_rate(self) -> bool:
        if self.rpm <= 0:
            return False
        now = time.monotonic()
        with self.lock:
            while self.calls and now - self.calls[0] > 60:
                self.calls.popleft()
            if len(self.calls) >= self.rpm:
                return True
            self.calls.append(now)
            return False


def create_app(rules_path=None, log_path=None, policy_path=None, max_inflight=None, rpm=None,
               t1_path=None, general_repo=None, general_calib=None, key_path=None) -> FastAPI:
    env = os.environ.get
    key = load_or_make_key(key_path or env("JEVGATE_KEY_FILE") or KEY_FILE)
    engine = Engine(rules_path or env("JEVGATE_RULES", HERE / "rules.yaml"),
                    policy_path or env("JEVGATE_POLICY", HERE / "policy.yaml"),
                    log_path or env("JEVGATE_LOG", HERE / "logs" / "decisions.jsonl"),
                    t1_path or env("JEVGATE_T1"),   # e.g. engine/models/t1_head_0.8b-8.npz; unset = T0 only
                    general_repo or env("JEVGATE_GENERAL"),   # e.g. mlx-community/Qwen3.5-4B-MLX-8bit
                    general_calib or env("JEVGATE_GENERAL_CALIB", HERE / "models" / "general_calib.json"))
    limits = Limits(max_inflight or int(env("JEVGATE_MAX_INFLIGHT", 16)),
                    rpm if rpm is not None else int(env("JEVGATE_RPM", 0)))
    app = FastAPI(title="jevgate", version=ENGINE)

    @app.middleware("http")
    async def request_id_and_limits(request: Request, call_next):
        rid = f"req_{uuid.uuid4().hex}"
        request.state.request_id = rid
        headers = {"x-typesafe-request-id": rid, "retry-after": "1"}
        if request.url.path in KEY_PATHS and not hmac.compare_digest(
                request.headers.get("authorization", "").encode(), f"Bearer {key}".encode()):
            return JSONResponse({"detail": "missing or wrong door key"}, status_code=403,
                                headers={"x-typesafe-request-id": rid})
        if limits.over_rate():
            return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429, headers=headers)
        if not limits.inflight.acquire(blocking=False):
            return JSONResponse({"detail": "Overloaded"}, status_code=529, headers=headers)
        try:
            response = await call_next(request)
        finally:
            limits.inflight.release()
        response.headers["x-typesafe-request-id"] = rid
        return response

    @app.get("/v1/models")
    def models() -> ModelMetadataList:
        return ModelMetadataList(models=[ModelMetadata(
            name=MODEL_NAME, description="T0 rules + path-aware policy, plus T1 (small model) for Bash when "
                                         "JEVGATE_T1 is set; general Choice/Score/Noul questions are answered by "
                                         + (engine.general.repo if engine.general else "nobody yet (not decided)") + ".",
            release_date="2026-09-26")])

    @app.post("/v1/systemone")
    def systemone(req: SystemOneRequest, request: Request) -> SystemOneResponse:
        return engine.systemone(req, request.state.request_id)

    @app.post("/v1/context")
    def context(ev: ContextEvent) -> ContextAck:
        return engine.record_context(ev)

    app.state.engine, app.state.limits = engine, limits
    return app


app = create_app()
