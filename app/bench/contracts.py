"""HTTP representations shared by the dashboard, CLI exports and OpenAPI."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ExperimentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", json_schema_extra={
        "example": {"name": "Refund review", "dataset_version_id": "refunds-v1",
                    "agent_config_ids": ["support-pro", "quick-assist"], "repetitions": 1}
    })
    name: str = Field(min_length=1, max_length=120)
    dataset_version_id: str
    agent_config_ids: list[str] = Field(min_length=1, max_length=4)
    repetitions: int = Field(default=1, ge=1, le=20, strict=True)


class Task(BaseModel):
    id: str
    name: str
    prompt: str
    category: str
    difficulty: str


class Dataset(BaseModel):
    id: str
    version: str
    name: str
    description: str
    tasks: list[Task]


class Agent(BaseModel):
    id: str
    name: str
    description: str
    kind: Literal["local", "openai"]
    model: str
    available: bool


class Catalog(BaseModel):
    agents: list[Agent]
    datasets: list[Dataset]


class Counts(BaseModel):
    total: int
    finished: int
    scored: int
    passed: int
    avg_latency_ms: float | None
    cost_usd: float | None


class Metric(Counts):
    agent_id: str
    agent_name: str


Status = Literal["queued", "running", "completed", "cancelled", "failed"]


class Summary(Counts):
    id: str
    name: str
    status: Status
    created_at: str
    example: bool
    dataset_id: str
    dataset_name: str
    dataset_version: str
    agent_ids: list[str]
    agent_names: list[str]
    repetitions: int
    metrics: list[Metric]


class Created(Summary):
    experiment_id: str
    planned_runs: int


class Check(BaseModel):
    name: str
    passed: bool
    detail: str


class Event(BaseModel):
    name: str
    kind: Literal["model", "tool"]
    status: str
    detail: str
    duration_ms: float


class Run(BaseModel):
    id: str
    task_id: str
    task_name: str
    prompt: str
    agent_id: str
    agent_name: str
    repetition: int
    status: Status
    passed: bool | None
    response: str
    latency_ms: float | None
    cost_usd: float | None
    tokens: int | None
    checks: list[Check]
    events: list[Event]
    error: str | None


class Detail(Summary):
    experiment_id: str
    progress: str
    runs: list[Run]
