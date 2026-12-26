"""Scheduler tests with hand-calculated examples."""
import pytest

from core.metrics import compute_metrics
from core.models import Process
from core.scheduler import run_scheduler


def job(pid, arrival, burst, priority=1):
    return Process(pid, f"Job-{pid}", "batch", arrival, burst, 100, priority)


JOBS = [job(1, 0, 5, 2), job(2, 1, 3, 3), job(3, 2, 8, 1), job(4, 3, 6, 4)]


@pytest.mark.parametrize("name, preemptive, expected, waiting", [
    ("fcfs", False, [(1, 0, 5), (2, 5, 8), (3, 8, 16), (4, 16, 22)], 5.75),
    ("sjf", False, [(1, 0, 5), (2, 5, 8), (4, 8, 14), (3, 14, 22)], 5.25),
    ("sjf", True, [(1, 0, 1), (2, 1, 4), (1, 4, 8), (4, 8, 14), (3, 14, 22)], 5.0),
    ("priority", False, [(1, 0, 5), (3, 5, 13), (2, 13, 16), (4, 16, 22)], 7.0),
])
def test_worked_examples(name, preemptive, expected, waiting):
    timeline = run_scheduler(name, JOBS, preemptive=preemptive)
    assert timeline == expected
    assert compute_metrics(JOBS, timeline)["avg_waiting"] == waiting


def test_round_robin():
    timeline = run_scheduler("round_robin", JOBS, quantum=2)
    assert timeline == [(1, 0, 2), (2, 2, 4), (3, 4, 6), (1, 6, 8), (4, 8, 10),
                        (2, 10, 11), (3, 11, 13), (1, 13, 14), (4, 14, 16),
                        (3, 16, 18), (4, 18, 20), (3, 20, 22)]
    assert compute_metrics(JOBS, timeline)["avg_waiting"] == 9.75


@pytest.mark.parametrize("name", ["fcfs", "sjf", "priority", "round_robin"])
def test_idle_gap_empty_and_input_unchanged(name):
    jobs = [job(1, 0, 2), job(2, 10, 2)]
    assert run_scheduler(name, jobs) == [(1, 0, 2), (2, 10, 12)]
    assert [p.burst for p in jobs] == [2, 2]
    assert run_scheduler(name, []) == []


def test_bad_input():
    with pytest.raises(ValueError):
        run_scheduler("unknown", JOBS)
    with pytest.raises(ValueError):
        run_scheduler("round_robin", JOBS, quantum=0)
