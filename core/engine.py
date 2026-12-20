"""Memory-aware simulation engine. Owner: Insharah."""
from core.models import Process


def run_simulation(processes: list[Process], total_mb: int, fit: str,
                   algorithm: str, quantum: int = 4, preemptive: bool = False) -> dict:
    """Chain memory_manager, scheduler and metrics. Returns processes, memory,
    timeline, metrics, waiting_for_memory, rejected."""
    raise NotImplementedError("TODO (Insharah)")
