"""Memory management. Owner: Insharah.

Contiguous allocation (First, Best, Worst Fit), fragmentation numbers,
freeing with hole merging, compaction, and page replacement (FIFO, LRU, Optimal).

All functions return NEW dicts; they never change the lists passed in.
"""
import copy
from collections import deque

from core.models import Process

STRATEGIES = ("first_fit", "best_fit", "worst_fit")
PAGING_ALGORITHMS = ("fifo", "lru", "optimal")


# ---------------------------------------------------------------- helpers
def _refresh(result: dict) -> dict:
    """Sort blocks and holes, then recompute every summary number."""
    result["blocks"].sort(key=lambda b: b["start"])
    result["free_blocks"].sort(key=lambda h: h["start"])
    used = sum(b["size"] for b in result["blocks"])
    free = sum(h["size"] for h in result["free_blocks"])
    largest = max((h["size"] for h in result["free_blocks"]), default=0)
    result["used_mb"] = used
    result["free_mb"] = free
    result["largest_free_mb"] = largest
    # External fragmentation: how much of the free memory is NOT in the largest hole.
    result["external_fragmentation_pct"] = (
        round((1 - largest / free) * 100, 2) if free > 0 else 0.0
    )
    result["utilization_pct"] = round(used / result["total_mb"] * 100, 2)
    return result


def _pick_hole(holes: list[dict], size: int, strategy: str) -> dict | None:
    """Choose a hole for a request of `size` MB using the given strategy."""
    candidates = [h for h in holes if h["size"] >= size]
    if not candidates:
        return None
    if strategy == "first_fit":                       # lowest address
        return min(candidates, key=lambda h: h["start"])
    if strategy == "best_fit":                        # smallest hole that fits
        return min(candidates, key=lambda h: (h["size"], h["start"]))
    # worst_fit: largest hole (ties: lowest address)
    return max(candidates, key=lambda h: (h["size"], -h["start"]))


def _coalesce(holes: list[dict]) -> list[dict]:
    """Merge holes that touch each other."""
    merged: list[dict] = []
    for h in sorted(holes, key=lambda h: h["start"]):
        if merged and merged[-1]["start"] + merged[-1]["size"] == h["start"]:
            merged[-1]["size"] += h["size"]
        else:
            merged.append(dict(h))
    return merged


# ------------------------------------------------------- contiguous memory
def try_allocate(result: dict, pid: int, memory_mb: int, strategy: str) -> bool:
    """Place one job into `result` (changed in place). Returns False if no hole fits.
    The engine uses this to admit waiting jobs after memory is freed."""
    hole = _pick_hole(result["free_blocks"], memory_mb, strategy)
    if hole is None:
        return False
    result["blocks"].append({"pid": pid, "start": hole["start"], "size": memory_mb})
    hole["start"] += memory_mb
    hole["size"] -= memory_mb
    if hole["size"] == 0:
        result["free_blocks"].remove(hole)
    _refresh(result)
    return True


def allocate(processes: list[Process], total_mb: int, strategy: str) -> dict:
    """Allocate memory for jobs in arrival order.

    strategy: first_fit | best_fit | worst_fit
    Jobs that do not fit right now go to `waiting_pids`.
    Jobs bigger than the whole RAM go to `rejected`.
    """
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown strategy '{strategy}', choose from {STRATEGIES}")
    if total_mb < 1:
        raise ValueError("total_mb must be at least 1")

    result = {
        "total_mb": total_mb,
        "strategy": strategy,
        "blocks": [],
        "free_blocks": [{"start": 0, "size": total_mb}],
        "waiting_pids": [],
        "rejected": [],
    }
    for p in sorted(processes, key=lambda p: (p.arrival, p.pid)):
        if p.memory_mb > total_mb:
            result["rejected"].append(p.pid)
        elif not try_allocate(result, p.pid, p.memory_mb, strategy):
            result["waiting_pids"].append(p.pid)
    return _refresh(result)


def free_block(result: dict, pid: int) -> dict:
    """Free the block of `pid` and merge neighbouring holes. Returns a new result."""
    new = copy.deepcopy(result)
    block = next((b for b in new["blocks"] if b["pid"] == pid), None)
    if block is None:
        raise ValueError(f"pid {pid} has no allocated block")
    new["blocks"].remove(block)
    new["free_blocks"].append({"start": block["start"], "size": block["size"]})
    new["free_blocks"] = _coalesce(new["free_blocks"])
    return _refresh(new)


def compact(result: dict) -> dict:
    """Slide all blocks to address 0 (keeping their order) and leave one hole.
    Adds `moved_mb` = amount of memory that had to be copied."""
    new = copy.deepcopy(result)
    new["blocks"].sort(key=lambda b: b["start"])
    cursor = 0
    moved = 0
    for b in new["blocks"]:
        if b["start"] != cursor:
            moved += b["size"]
            b["start"] = cursor
        cursor += b["size"]
    free = new["total_mb"] - cursor
    new["free_blocks"] = [{"start": cursor, "size": free}] if free > 0 else []
    new["moved_mb"] = moved
    return _refresh(new)


# ------------------------------------------------------------------ paging
def _next_use(reference: list[int], i: int, page: int) -> float:
    """Index of the next use of `page` after position i (infinity if never)."""
    for j in range(i + 1, len(reference)):
        if reference[j] == page:
            return j
    return float("inf")


def simulate_paging(reference_string: list[int], frames: int, algorithm: str) -> dict:
    """Page replacement. algorithm: fifo | lru | optimal."""
    if frames < 1:
        raise ValueError("frames must be at least 1")
    if algorithm not in PAGING_ALGORITHMS:
        raise ValueError(f"unknown algorithm '{algorithm}', choose from {PAGING_ALGORITHMS}")

    slots: list[int | None] = [None] * frames
    fifo_queue: deque[int] = deque()      # load order (used by FIFO)
    last_used: dict[int, int] = {}        # last access time (used by LRU)
    steps = []
    faults = 0

    for i, page in enumerate(reference_string):
        fault = page not in slots
        if fault:
            faults += 1
            if None in slots:                         # free frame available
                idx = slots.index(None)
            else:                                     # choose a victim
                if algorithm == "fifo":
                    victim = fifo_queue.popleft()
                elif algorithm == "lru":
                    victim = min(slots, key=lambda pg: last_used[pg])
                else:                                 # optimal
                    victim = max(slots, key=lambda pg: _next_use(reference_string, i, pg))
                idx = slots.index(victim)
            slots[idx] = page
            if algorithm == "fifo":
                fifo_queue.append(page)
        last_used[page] = i
        steps.append({"page": page, "frames": list(slots), "fault": fault})

    total = len(reference_string)
    return {
        "algorithm": algorithm,
        "frames": frames,
        "faults": faults,
        "hits": total - faults,
        "fault_rate": round(faults / total, 4) if total else 0.0,
        "steps": steps,
    }
