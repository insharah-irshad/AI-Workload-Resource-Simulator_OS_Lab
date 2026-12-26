import pytest

from core.models import Process
from core import engine


def fake_scheduler(name, jobs, quantum=4, preemptive=False):
    """Simple FCFS-like scheduler for independent engine testing."""
    timeline = []
    current_time = 0

    for process in sorted(jobs, key=lambda p: (p.arrival, p.pid)):
        start = max(current_time, process.arrival)
        end = start + process.burst

        timeline.append((process.pid, start, end))
        current_time = end

    return timeline


def test_engine_releases_memory_and_admits_waiting_process(monkeypatch):
    monkeypatch.setattr(engine, "run_scheduler", fake_scheduler)

    processes = [
        Process(1, "Training-1", "training", 0, 5, 70, 2),
        Process(2, "Inference-1", "inference", 0, 3, 60, 1),
        Process(3, "LLM-1", "llm", 0, 8, 120, 2),
    ]

    result = engine.run_simulation(
        processes=processes,
        total_mb=100,
        fit="first_fit",
        algorithm="fcfs",
    )

    assert result["timeline"] == [
        (1, 0, 5),
        (2, 5, 8),
    ]

    assert result["waiting_for_memory"] == [2]
    assert result["rejected"] == [3]
    assert result["metrics"]["per_process"][1]["waiting"] == 5
    assert result["memory"]["free_mb"] == 100
    assert result["memory"]["blocks"] == []


def test_engine_handles_empty_process_list():
    result = engine.run_simulation(
        processes=[],
        total_mb=100,
        fit="first_fit",
        algorithm="fcfs",
    )

    assert result["timeline"] == []
    assert result["metrics"]["per_process"] == []
    assert result["rejected"] == []
    assert result["waiting_for_memory"] == []


def test_engine_rejects_incomplete_scheduler_execution(monkeypatch):
    def incomplete_scheduler(name, jobs, quantum=4, preemptive=False):
        process = jobs[0]
        return [(process.pid, process.arrival, process.arrival + 2)]

    monkeypatch.setattr(engine, "run_scheduler", incomplete_scheduler)

    processes = [
        Process(1, "Training-1", "training", 0, 5, 70, 2),
    ]

    with pytest.raises(RuntimeError, match="did not fully execute"):
        engine.run_simulation(
            processes=processes,
            total_mb=100,
            fit="first_fit",
            algorithm="fcfs",
        )
