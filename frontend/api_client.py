"""One function per backend endpoint. The dashboard only talks to the API through this file."""
import requests

BASE_URL = "http://127.0.0.1:8000"
TIMEOUT = 20


class ApiError(Exception):
    """Raised with a message that is safe to show to the user."""


def _format_detail(detail) -> str:
    if isinstance(detail, list):                       # Pydantic validation errors
        parts = []
        for d in detail:
            where = ".".join(str(x) for x in d.get("loc", []) if x != "body")
            parts.append(f"{where}: {d.get('msg')}" if where else str(d.get("msg")))
        return "; ".join(parts)
    return str(detail)


def _request(method: str, path: str, payload: dict | None = None) -> dict:
    try:
        r = requests.request(method, f"{BASE_URL}{path}", json=payload, timeout=TIMEOUT)
    except requests.exceptions.RequestException:
        raise ApiError("Backend not reachable. Start it with: uvicorn api.main:app --reload")
    if r.status_code in (400, 422):
        try:
            detail = r.json().get("detail")
        except ValueError:
            detail = r.text
        raise ApiError(f"Invalid input: {_format_detail(detail)}")
    if not r.ok:
        raise ApiError(f"Server error {r.status_code}")
    return r.json()


def health() -> dict:
    return _request("GET", "/api/health")


# ---- full simulation and comparison
def run_simulation(payload: dict) -> dict:
    return _request("POST", "/api/simulate/run", payload)


def compare(payload: dict) -> dict:
    return _request("POST", "/api/compare", payload)


# ---- memory
def simulate_memory(processes: list[dict], total_ram_mb: int, strategy: str) -> dict:
    return _request("POST", "/api/simulate/memory",
                    {"processes": processes, "total_ram_mb": total_ram_mb, "strategy": strategy})


def free_jobs(memory: dict, pids: list[int]) -> dict:
    return _request("POST", "/api/simulate/free", {"memory": memory, "pids": pids})


def admit_jobs(memory: dict, jobs: list[dict], strategy: str | None = None) -> dict:
    return _request("POST", "/api/simulate/admit",
                    {"memory": memory, "jobs": jobs, "strategy": strategy})


def compact_memory(memory: dict) -> dict:
    return _request("POST", "/api/simulate/compact", {"memory": memory})


def simulate_paging(reference_string: list[int], frames: int, algorithm: str) -> dict:
    return _request("POST", "/api/simulate/paging",
                    {"reference_string": reference_string, "frames": frames,
                     "algorithm": algorithm})


# ---- real system
def system_live() -> dict:
    return _request("GET", "/api/system/live")


def start_stress(cpu: int, vm: int, vm_mb: int, seconds: int) -> dict:
    return _request("POST", "/api/system/stress",
                    {"cpu": cpu, "vm": vm, "vm_mb": vm_mb, "seconds": seconds})


def stop_stress() -> dict:
    return _request("POST", "/api/system/stress/stop", {})
