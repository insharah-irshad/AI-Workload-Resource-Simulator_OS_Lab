"""CPU endpoints. Owner: Ashweena."""
from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["cpu"])

# TODO (Ashweena): POST /api/simulate/cpu, POST /api/demo/nice
