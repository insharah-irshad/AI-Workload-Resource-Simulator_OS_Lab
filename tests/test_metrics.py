import pytest

from core.metrics import compute_metrics
from core.models import Process
from core.system_monitor import check_limits


def job(pid, arrival, burst):
    return Process(pid, f"J{pid}", "batch", arrival, burst, 256, 4)


def test_worked_example():
    jobs = [job(1, 0, 5), job(2, 1, 3), job(3, 2, 8), job(4, 3, 6)]
    m = compute_metrics(jobs, [(1, 0, 5), (2, 5, 8), (3, 8, 16), (4, 16, 22)])
    assert (m["avg_waiting"], m["avg_turnaround"], m["avg_response"]) == (5.75, 11.25, 5.75)
    assert (m["makespan"], m["context_switches"], m["cpu_utilization_pct"]) == (22, 3, 100)
    assert round(m["throughput"], 2) == 0.18


def test_idle_gap_and_skipped_job():
    jobs = [job(1, 0, 2), job(2, 10, 2), job(3, 0, 9)]
    m = compute_metrics(jobs, [(1, 0, 2), (2, 10, 12)])
    assert m["cpu_utilization_pct"] == 33.33
    assert len(m["per_process"]) == 2


def test_empty():
    assert compute_metrics([], [])["makespan"] == 0


@pytest.mark.parametrize("args", [(5, 0, 0, 10), (1, 3, 1, 10), (1, 2, 5000, 10), (1, 0, 0, 61)])
def test_stress_limits(args):
    with pytest.raises(ValueError):
        check_limits(*args, total_mb=8000)
