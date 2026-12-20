"""Pydantic request/response models. Owner: Insharah."""
from pydantic import BaseModel, Field


class ProcessModel(BaseModel):
    pid: int
    name: str
    workload_type: str
    arrival: int = Field(ge=0)
    burst: int = Field(ge=1)
    memory_mb: int = Field(ge=1)
    priority: int = Field(ge=1)


class SegmentModel(BaseModel):
    pid: int
    start: int
    end: int


class SimulationRequest(BaseModel):
    num_jobs: int = Field(10, ge=1, le=100)
    mix: dict[str, int] = {"training": 1, "inference": 4, "preprocessing": 2,
                           "llm": 1, "batch": 2}
    seed: int | None = 42
    total_ram_mb: int = Field(16384, ge=1024)
    fit: str = "best_fit"
    algorithm: str = "round_robin"
    quantum: int = Field(4, ge=1, le=100)
    preemptive: bool = False
