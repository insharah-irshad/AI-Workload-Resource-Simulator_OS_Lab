"""AI workload generator. Owner: Aiman."""
from core.models import Process

PROFILES = {
    "training":      {"burst": (40, 80), "memory": (4096, 8192),  "priority": 4},
    "inference":     {"burst": (2, 8),   "memory": (512, 1536),   "priority": 1},
    "preprocessing": {"burst": (10, 25), "memory": (1024, 2048),  "priority": 3},
    "llm":           {"burst": (25, 50), "memory": (6144, 10240), "priority": 2},
    "batch":         {"burst": (10, 20), "memory": (256, 1024),   "priority": 4},
}


def generate_workload(n: int, mix: dict[str, int], seed: int | None = None,
                      max_arrival: int = 20) -> list[Process]:
    """Create n jobs from the mix weights. Same seed gives the same jobs."""
    raise NotImplementedError("TODO (Aiman): see docs/plan/aiman.md section 3")
