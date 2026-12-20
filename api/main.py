"""FastAPI app shell. Owner: Insharah."""
from fastapi import FastAPI

from api import routes_cpu, routes_memory, routes_metrics

app = FastAPI(
    title="AI Workload Resource Simulator",
    description="Simulates AI workloads and shows how CPU scheduling and memory "
                "allocation affect performance.",
    version="0.1.0",
)

app.include_router(routes_cpu.router)
app.include_router(routes_memory.router)
app.include_router(routes_metrics.router)


@app.get("/api/health", tags=["system"])
def health() -> dict:
    return {"status": "ok", "service": "ai-workload-simulator"}

# TODO (Insharah): POST /api/simulate/run and POST /api/compare
