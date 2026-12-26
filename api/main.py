"""FastAPI application shell. Owner: Insharah."""

from fastapi import FastAPI, HTTPException

from api import routes_cpu, routes_memory, routes_metrics
from api.schemas import SimulationRequest, CompareRequest
from core.workloads import generate_workload
from core.engine import run_simulation
from core.memory_manager import STRATEGIES
from core.scheduler import SCHEDULERS
from core.models import Process


app = FastAPI(
    title="AI Workload Resource Simulator",
    description=(
        "Simulates AI workloads and shows how CPU scheduling "
        "and memory allocation affect performance."
    ),
    version="0.1.0",
)

app.include_router(routes_cpu.router)
app.include_router(routes_memory.router)
app.include_router(routes_metrics.router)


@app.get("/api/health", tags=["system"])
def health() -> dict:
    return {"status": "ok", "service": "ai-workload-simulator"}


def _generate_processes(request) -> list[Process]:
    """Generate and validate the workload."""
    try:
        return generate_workload(
            n=request.num_jobs,
            mix=request.mix,
            seed=request.seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _validate_options(algorithm: str, fit: str) -> None:
    """Reject unsupported CPU algorithms and memory strategies."""
    if algorithm not in SCHEDULERS:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown CPU algorithm: {algorithm}",
        )

    if fit not in STRATEGIES:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown memory strategy: {fit}",
        )


def _serialize_processes(processes: list[Process]) -> list[dict]:
    """Convert Process dataclasses into JSON-friendly dictionaries."""
    return [
        {
            "pid": p.pid,
            "name": p.name,
            "workload_type": p.workload_type,
            "arrival": p.arrival,
            "burst": p.burst,
            "memory_mb": p.memory_mb,
            "priority": p.priority,
        }
        for p in processes
    ]


def _run_one(
    processes: list[Process],
    total_ram_mb: int,
    fit: str,
    algorithm: str,
    quantum: int,
    preemptive: bool,
) -> dict:
    """Run one CPU + memory simulation."""
    try:
        result = run_simulation(
            processes=processes,
            total_mb=total_ram_mb,
            fit=fit,
            algorithm=algorithm,
            quantum=quantum,
            preemptive=preemptive,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "algorithm": algorithm,
        "memory_strategy": fit,
        "timeline": result["timeline"],
        "metrics": result["metrics"],
        "memory": result["memory"],
        "waiting_for_memory": result["waiting_for_memory"],
        "rejected": result["rejected"],
    }


@app.post("/api/simulate/run", tags=["simulation"])
def simulate_run(request: SimulationRequest) -> dict:
    """Generate a workload and run one complete simulation."""
    _validate_options(request.algorithm, request.fit)

    processes = _generate_processes(request)

    result = _run_one(
        processes=processes,
        total_ram_mb=request.total_ram_mb,
        fit=request.fit,
        algorithm=request.algorithm,
        quantum=request.quantum,
        preemptive=request.preemptive,
    )

    return {
        "processes": _serialize_processes(processes),
        "seed": request.seed,
        "num_jobs": len(processes),
        "total_ram_mb": request.total_ram_mb,
        "result": result,
    }


@app.post("/api/compare", tags=["simulation"])
def compare(request: CompareRequest) -> dict:
    """
    Compare all 4 CPU algorithms against all 3 memory strategies.

    The workload is generated once and reused for all 12 simulations.
    """
    processes = _generate_processes(request)

    algorithms = list(SCHEDULERS)
    strategies = list(STRATEGIES)

    results = []

    for algorithm in algorithms:
        for fit in strategies:
            result = _run_one(
                processes=processes,
                total_ram_mb=request.total_ram_mb,
                fit=fit,
                algorithm=algorithm,
                quantum=request.quantum,
                preemptive=request.preemptive,
            )
            results.append(result)

    return {
        "seed": request.seed,
        "num_jobs": len(processes),
        "total_ram_mb": request.total_ram_mb,
        "algorithms": algorithms,
        "memory_strategies": strategies,
        "total_combinations": len(results),
        "processes": _serialize_processes(processes),
        "results": results,
    }
