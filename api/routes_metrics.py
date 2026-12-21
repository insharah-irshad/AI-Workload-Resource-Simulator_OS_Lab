"""Workload, metrics and system endpoints. Owner: Aiman."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from api.schemas import ProcessModel, SegmentModel
from core import system_monitor
from core.metrics import compute_metrics
from core.models import Process
from core.workloads import generate_workload

router = APIRouter(prefix="/api", tags=["metrics"])


class WorkloadRequest(BaseModel):
    num_jobs: int = 10
    mix: dict[str, int] = {"inference": 4, "training": 1}
    seed: int | None = 42


class MetricsRequest(BaseModel):
    processes: list[ProcessModel]
    timeline: list[SegmentModel]


class StressRequest(BaseModel):
    cpu: int = 2
    vm: int = 1
    vm_mb: int = 512
    seconds: int = 20


@router.post("/workloads/generate")
def generate(req: WorkloadRequest) -> dict:
    try:
        return {"processes": generate_workload(req.num_jobs, req.mix, req.seed)}
    except ValueError as error:
        raise HTTPException(422, str(error))


@router.post("/metrics")
def metrics(req: MetricsRequest) -> dict:
    processes = [Process(**p.model_dump()) for p in req.processes]
    timeline = [(s.pid, s.start, s.end) for s in req.timeline]
    return compute_metrics(processes, timeline)


@router.get("/system/live")
def live() -> dict:
    return system_monitor.get_live_stats()


@router.post("/system/stress")
def stress(req: StressRequest) -> dict:
    try:
        return system_monitor.start_stress(**req.model_dump())
    except ValueError as error:
        raise HTTPException(422, str(error))


@router.post("/system/stress/stop")
def stress_stop() -> dict:
    return system_monitor.stop_stress()
