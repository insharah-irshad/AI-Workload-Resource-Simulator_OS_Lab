import pytest

from core.workloads import PROFILES, generate_workload

MIX = {"training": 1, "inference": 1, "llm": 1}


def test_seed():
    assert generate_workload(10, MIX, 1) == generate_workload(10, MIX, 1)
    assert generate_workload(10, MIX, 1) != generate_workload(10, MIX, 2)


@pytest.mark.parametrize("n", [1, 7, 10, 100])
def test_count_pids_and_ranges(n):
    jobs = generate_workload(n, MIX, 5)
    assert [j.pid for j in jobs] == list(range(1, n + 1))
    for j in jobs:
        p = PROFILES[j.workload_type]
        assert p["burst"][0] <= j.burst <= p["burst"][1]
        assert p["memory"][0] <= j.memory_mb <= p["memory"][1]
        assert j.priority == p["priority"]


@pytest.mark.parametrize("n,mix", [(0, MIX), (5, {"x": 1}), (5, {"llm": 0})])
def test_invalid(n, mix):
    with pytest.raises(ValueError):
        generate_workload(n, mix)
