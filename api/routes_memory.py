"""Memory endpoints. Owner: Insharah."""
from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["memory"])

# TODO (Insharah): /simulate/memory, /simulate/compact, /simulate/paging, /demo/cgroup
