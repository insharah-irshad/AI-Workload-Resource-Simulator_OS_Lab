"""Shared data contract. FROZEN: do not change without telling everyone."""
from dataclasses import dataclass

WORKLOAD_TYPES = ("training", "inference", "preprocessing", "llm", "batch")


@dataclass
class Process:
    pid: int
    name: str            # e.g. "Inference-2"
    workload_type: str   # one of WORKLOAD_TYPES
    arrival: int         # arrival time
    burst: int           # CPU time needed
    memory_mb: int       # RAM needed
    priority: int        # 1 = highest


Segment = tuple[int, int, int]   # (pid, start, end)
Timeline = list[Segment]
