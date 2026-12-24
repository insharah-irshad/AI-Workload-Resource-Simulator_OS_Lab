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


class MemoryRequest(BaseModel):
    processes: list[ProcessModel] = Field(min_length=1, max_length=200)
    total_ram_mb: int = Field(16384, ge=1024)
    strategy: str = "best_fit"


class CompactRequest(BaseModel):
    memory: dict          # a MemoryResult returned by /api/simulate/memory


class PagingRequest(BaseModel):
    reference_string: list[int] = Field(min_length=1, max_length=200)
    frames: int = Field(3, ge=1, le=20)
    algorithm: str = "fifo"
