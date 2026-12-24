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
