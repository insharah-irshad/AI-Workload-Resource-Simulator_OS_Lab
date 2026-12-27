"""Pydantic request/response models. Owner: Insharah."""

from pydantic import BaseModel, Field


DEFAULT_MIX = {
    "training": 1,
    "inference": 4,
    "preprocessing": 2,
    "llm": 1,
    "batch": 2,
}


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
    mix: dict[str, int] = Field(default_factory=lambda: DEFAULT_MIX.copy())
    seed: int | None = 42
    total_ram_mb: int = Field(16384, ge=1024)
    fit: str = "best_fit"
    algorithm: str = "round_robin"
    quantum: int = Field(4, ge=1, le=100)
    preemptive: bool = False


class CompareRequest(BaseModel):
    num_jobs: int = Field(10, ge=1, le=100)
    mix: dict[str, int] = Field(default_factory=lambda: DEFAULT_MIX.copy())
    seed: int | None = 42
    total_ram_mb: int = Field(16384, ge=1024)
    quantum: int = Field(4, ge=1, le=100)
    preemptive: bool = False


class MemoryRequest(BaseModel):
    processes: list[ProcessModel] = Field(min_length=1, max_length=200)
    total_ram_mb: int = Field(16384, ge=1024)
    strategy: str = "best_fit"


class CompactRequest(BaseModel):
    memory: dict


class PagingRequest(BaseModel):
    reference_string: list[int] = Field(min_length=1, max_length=200)
    frames: int = Field(3, ge=1, le=20)
    algorithm: str = "fifo"


class FreeRequest(BaseModel):
    memory: dict                                  # a MemoryResult
    pids: list[int] = Field(min_length=1, max_length=100)


class JobMemory(BaseModel):
    pid: int
    memory_mb: int = Field(ge=1)


class AdmitRequest(BaseModel):
    memory: dict                                  # a MemoryResult
    jobs: list[JobMemory] = Field(min_length=1, max_length=200)
    strategy: str | None = None                   # default: strategy stored in memory
