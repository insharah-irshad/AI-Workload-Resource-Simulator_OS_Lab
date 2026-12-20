"""Performance metrics. Owner: Aiman."""
from core.models import Process, Timeline


def compute_metrics(processes: list[Process], timeline: Timeline) -> dict:
    """Return per_process list, averages, cpu_utilization_pct, throughput,
    makespan and context_switches. See docs/plan/aiman.md section 4."""
    raise NotImplementedError("TODO (Aiman)")
