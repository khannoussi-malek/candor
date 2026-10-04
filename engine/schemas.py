"""Jev-compatible request/response models (TypeSafe OpenAPI 0.2.0, verified 2026-09-26)
plus our `gate` extension field. The official SDK ignores extra fields (extra="ignore")."""
from typing import Annotated, Any, Literal, Optional, Union

from pydantic import BaseModel, Field

JSON = Union[str, dict[str, Any], list[Any]]


class NoulCriteria(BaseModel):
    true: Optional[JSON] = None
    false: Optional[JSON] = None


class NoulQuestion(BaseModel):
    type: Literal["noul"]
    instructions: Optional[JSON] = None
    criteria: Optional[NoulCriteria] = None


class ChoiceQuestion(BaseModel):
    type: Literal["choice"]
    instructions: Optional[JSON] = None
    criteria: dict[str, Optional[JSON]] = Field(min_length=1, max_length=255)  # Jev: max 255 options


class ScoreQuestion(BaseModel):
    type: Literal["score"]
    instructions: Optional[JSON] = None
    criteria: list[JSON] = Field(min_length=1, max_length=10)  # Jev: max 10 levels


Question = Annotated[Union[NoulQuestion, ChoiceQuestion, ScoreQuestion], Field(discriminator="type")]


class SessionRef(BaseModel):
    """Our extension (M7-prep): which Claude Code session and tool call a gate question is about.
    Kept out of `state` so the exact-answer cache still works."""
    session_id: Optional[str] = None
    tool_use_id: Optional[str] = None
    agent_id: Optional[str] = None
    transcript_path: Optional[str] = None   # M7: the gate checks stored prompts against the transcript


class SystemOneRequest(BaseModel):
    state: JSON
    model: str
    questions: dict[str, Question] = Field(min_length=1)
    session: Optional[SessionRef] = None


class NoulAnswer(BaseModel):
    type: Literal["noul"] = "noul"
    noul: float


class ChoiceAnswer(BaseModel):
    type: Literal["choice"] = "choice"
    choice: str
    confidence: float
    probabilities: dict[str, float]


class ScoreAnswer(BaseModel):
    type: Literal["score"] = "score"
    score: float
    confidence: float
    legend: dict[str, JSON]
    probabilities: dict[str, float]


Answer = Union[NoulAnswer, ChoiceAnswer, ScoreAnswer]


class Usage(BaseModel):
    input_tokens: int
    output_tokens: int


# ---- our extension: how each answer was reached ----

class Reason(BaseModel):
    type: Literal["rule", "policy", "error", "no_tier", "model", "cause"]
    id: str
    text: str


class QuestionVerdict(BaseModel):
    status: Literal["decided", "not_decided"]
    tier: str
    reasons: list[Reason]
    cached: bool = False


class GateInfo(BaseModel):
    record_id: str
    request_id: str
    engine: str
    rules_version: str
    policy_version: str
    questions: dict[str, QuestionVerdict]
    latency_ms: float


class SystemOneResponse(BaseModel):
    model: str
    answers: dict[str, Answer]
    usage: Usage
    gate: GateInfo


# ---- our extension: session context for T2 (POST /v1/context, sent by doors/claude_code/context.sh) ----

class ContextCall(BaseModel):
    tool_use_id: str
    tool_name: Optional[str] = None
    text: str = ""


class ContextEvent(BaseModel):
    session_id: str = Field(min_length=1)
    agent_id: Optional[str] = None
    event: Literal["prompt", "result", "batch"]
    tool_use_id: Optional[str] = None
    tool_name: Optional[str] = None
    text: str = ""
    calls: list[ContextCall] = []
    history: Optional[int] = None     # prompt: assistant messages already in the transcript (None = unknown)


class ContextAck(BaseModel):
    """Only "ok": the sender learns nothing about the session (M7-prep S1 e)."""
    status: Literal["ok"] = "ok"


class ModelMetadata(BaseModel):
    name: str
    description: str
    release_date: str


class ModelMetadataList(BaseModel):
    models: list[ModelMetadata]
