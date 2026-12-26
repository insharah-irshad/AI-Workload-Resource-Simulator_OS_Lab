"""CPU endpoints. Owner: Ashweena."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from api.schemas import ProcessModel
from core.models import Process
from core.nice_demo import run_nice_demo
from core.scheduler import run_scheduler

router = APIRouter(prefix="/api", tags=["cpu"])


class CpuRequest(BaseModel):
    processes: list[ProcessModel] = Field(min_length=1, max_length=200)
    algorithm: str = "round_robin"
    quantum: int = Field(4, ge=1, le=100)
    preemptive: bool = False


class NiceRequest(BaseModel):
    seconds: int = Field(5, ge=1, le=10)


@router.post("/simulate/cpu")
def simulate_cpu(req: CpuRequest) -> dict:
    """Run one scheduling algorithm on the given jobs."""
    processes = [Process(**p.model_dump()) for p in req.processes]
    try:
        timeline = run_scheduler(req.algorithm, processes, req.quantum, req.preemptive)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    switches = sum(a[0] != b[0] for a, b in zip(timeline, timeline[1:]))
    return {"timeline": [{"pid": pid, "start": s, "end": e} for pid, s, e in timeline],
            "context_switches": switches}


@router.post("/demo/nice")
def demo_nice(req: NiceRequest) -> dict:
    """Show how nice values change real CPU share."""
    return run_nice_demo(req.seconds)
