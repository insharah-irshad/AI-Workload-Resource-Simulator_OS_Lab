"""Memory endpoints. Owner: Insharah."""
from fastapi import APIRouter, HTTPException

from api.schemas import CompactRequest, MemoryRequest, PagingRequest
from core import memory_manager
from core.cgroup_demo import run_cgroup_demo
from core.models import Process

router = APIRouter(prefix="/api", tags=["memory"])

REQUIRED_MEMORY_KEYS = {"total_mb", "blocks", "free_blocks"}


@router.post("/simulate/memory")
def simulate_memory(req: MemoryRequest) -> dict:
    """Allocate memory for the given jobs with First, Best or Worst Fit."""
    procs = [Process(**p.model_dump()) for p in req.processes]
    try:
        return memory_manager.allocate(procs, req.total_ram_mb, req.strategy)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.post("/simulate/compact")
def simulate_compact(req: CompactRequest) -> dict:
    """Compact a memory result: move all blocks together, leave one hole."""
    missing = REQUIRED_MEMORY_KEYS - req.memory.keys()
    if missing:
        raise HTTPException(status_code=422,
                            detail=f"memory result is missing: {sorted(missing)}")
    return memory_manager.compact(req.memory)


@router.post("/simulate/paging")
def simulate_paging(req: PagingRequest) -> dict:
    """Page replacement with FIFO, LRU or Optimal."""
    try:
        return memory_manager.simulate_paging(req.reference_string, req.frames, req.algorithm)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

@router.post("/demo/cgroup")
def demo_cgroup(limit_mb: int = 300) -> dict:
    """Demonstrate a real memory limit using Linux cgroups."""
    try:
        return run_cgroup_demo(limit_mb)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


# ---- free / admit: used by the Memory tab to demonstrate fragmentation ----
import copy as _copy

from fastapi import HTTPException

from api.schemas import AdmitRequest, FreeRequest
from core import memory_manager


def _require_memory_keys(memory: dict) -> None:
    missing = {"total_mb", "blocks", "free_blocks"} - memory.keys()
    if missing:
        raise HTTPException(status_code=422,
                            detail=f"memory result is missing: {sorted(missing)}")


@router.post("/simulate/free")
def simulate_free(req: FreeRequest) -> dict:
    """Free the memory of finished jobs. Neighbouring holes are merged."""
    _require_memory_keys(req.memory)
    result = req.memory
    try:
        for pid in req.pids:
            result = memory_manager.free_block(result, pid)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return result


@router.post("/simulate/admit")
def simulate_admit(req: AdmitRequest) -> dict:
    """Retry loading waiting jobs into the current memory, in the order given."""
    _require_memory_keys(req.memory)
    strategy = req.strategy or req.memory.get("strategy", "best_fit")
    if strategy not in memory_manager.STRATEGIES:
        raise HTTPException(status_code=422, detail=f"unknown strategy '{strategy}'")
    loaded = {b["pid"] for b in req.memory["blocks"]}
    already = [j.pid for j in req.jobs if j.pid in loaded]
    if already:
        raise HTTPException(status_code=422, detail=f"pids already in memory: {already}")

    new = _copy.deepcopy(req.memory)
    admitted = []
    for job in req.jobs:
        if memory_manager.try_allocate(new, job.pid, job.memory_mb, strategy):
            admitted.append(job.pid)
    new["waiting_pids"] = [p for p in new.get("waiting_pids", []) if p not in admitted]
    new["admitted_pids"] = admitted
    return new
