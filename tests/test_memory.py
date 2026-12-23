import pytest

from core.memory_manager import (
    allocate, compact, free_block, simulate_paging, try_allocate,
)
from core.models import Process


def job(pid, mem, arrival=0):
    return Process(pid, f"J{pid}", "batch", arrival, 5, mem, 1)


def three_jobs_result():
    """1000 MB RAM with three 300 MB jobs: A(0-300) B(300-600) C(600-900), hole 900-1000."""
    return allocate([job(1, 300), job(2, 300), job(3, 300)], 1000, "first_fit")


# ----------------------------------------------------------- fit strategies
def holes_state():
    """Three holes: H1 start 0 size 300, H2 start 400 size 600, H3 start 1100 size 200."""
    return {
        "total_mb": 1500,
        "blocks": [],
        "free_blocks": [
            {"start": 0, "size": 300},
            {"start": 400, "size": 600},
            {"start": 1100, "size": 200},
        ],
    }


def test_first_fit_uses_lowest_address():
    s = holes_state()
    assert try_allocate(s, 9, 150, "first_fit")
    assert s["blocks"][0]["start"] == 0


def test_best_fit_uses_smallest_hole_that_fits():
    s = holes_state()
    assert try_allocate(s, 9, 150, "best_fit")
    assert s["blocks"][0]["start"] == 1100


def test_worst_fit_uses_largest_hole():
    s = holes_state()
    assert try_allocate(s, 9, 150, "worst_fit")
    assert s["blocks"][0]["start"] == 400


def test_allocation_happens_in_arrival_order():
    jobs = [job(1, 400, arrival=5), job(2, 300, arrival=0)]
    r = allocate(jobs, 500, "first_fit")
    assert [b["pid"] for b in r["blocks"]] == [2]
    assert r["waiting_pids"] == [1]


def test_job_bigger_than_ram_is_rejected():
    r = allocate([job(1, 2000)], 1000, "best_fit")
    assert r["rejected"] == [1]
    assert r["blocks"] == []


def test_summary_numbers():
    r = three_jobs_result()
    assert r["used_mb"] == 900
    assert r["free_mb"] == 100
    assert r["utilization_pct"] == 90.0
    assert r["external_fragmentation_pct"] == 0.0     # one single hole


def test_invalid_strategy_and_size():
    with pytest.raises(ValueError):
        allocate([job(1, 100)], 1000, "magic_fit")
    with pytest.raises(ValueError):
        allocate([job(1, 100)], 0, "first_fit")


def test_inputs_are_not_modified():
    jobs = [job(1, 300), job(2, 300)]
    snapshot = [(p.pid, p.memory_mb, p.arrival) for p in jobs]
    r = allocate(jobs, 1000, "first_fit")
    assert [(p.pid, p.memory_mb, p.arrival) for p in jobs] == snapshot
    before = [dict(b) for b in r["blocks"]]
    free_block(r, 1)
    assert r["blocks"] == before                      # original result untouched


# ------------------------------------------------- fragmentation and freeing
def test_fragmentation_blocks_a_big_job_even_when_total_free_is_enough():
    r = free_block(three_jobs_result(), 1)            # holes: 0-300 and 900-1000
    assert r["free_mb"] == 400
    assert r["largest_free_mb"] == 300
    assert r["external_fragmentation_pct"] == 25.0    # (1 - 300/400) * 100
    assert try_allocate(r, 4, 350, "first_fit") is False


def test_adjacent_holes_are_merged():
    r = free_block(three_jobs_result(), 1)
    r = free_block(r, 2)                              # 0-300 and 300-600 join
    assert len(r["free_blocks"]) == 2
    assert r["free_blocks"][0] == {"start": 0, "size": 600}


def test_free_unknown_pid_raises():
    with pytest.raises(ValueError):
        free_block(three_jobs_result(), 99)


def test_compaction_leaves_one_hole():
    r = free_block(three_jobs_result(), 1)            # B at 300, C at 600
    c = compact(r)
    assert [(b["pid"], b["start"]) for b in c["blocks"]] == [(2, 0), (3, 300)]
    assert c["free_blocks"] == [{"start": 600, "size": 400}]
    assert c["external_fragmentation_pct"] == 0.0
    assert c["moved_mb"] == 600
    assert try_allocate(c, 4, 350, "first_fit") is True


# ------------------------------------------------------------------ paging
BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]


def test_fifo_belady_anomaly():
    assert simulate_paging(BELADY, 3, "fifo")["faults"] == 9
    assert simulate_paging(BELADY, 4, "fifo")["faults"] == 10     # more frames, more faults


def test_lru_has_no_anomaly():
    assert simulate_paging(BELADY, 3, "lru")["faults"] == 10
    assert simulate_paging(BELADY, 4, "lru")["faults"] == 8


def test_optimal_is_best():
    assert simulate_paging(BELADY, 3, "optimal")["faults"] == 7


def test_paging_result_shape():
    r = simulate_paging([1, 2, 1], 2, "fifo")
    assert r["faults"] == 2 and r["hits"] == 1
    assert r["fault_rate"] == round(2 / 3, 4)
    assert r["steps"][0] == {"page": 1, "frames": [1, None], "fault": True}
    assert r["steps"][2]["fault"] is False


def test_paging_validation():
    with pytest.raises(ValueError):
        simulate_paging([1, 2], 0, "fifo")
    with pytest.raises(ValueError):
        simulate_paging([1, 2], 2, "clock")
    assert simulate_paging([], 3, "lru")["fault_rate"] == 0.0
