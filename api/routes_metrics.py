"""Workload, metrics and system endpoints. Owner: Aiman."""
from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["metrics"])

# TODO (Aiman): /workloads/generate, /metrics, /system/live, /system/stress, /system/stress/stop
