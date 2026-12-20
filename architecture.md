# Architecture: AI Workload Resource Simulator

## 1. Architecture Style

A **layered, modular system** with a clear boundary between the user interface, the API, and the simulation core.

- The **frontend** (Streamlit) never imports simulation code. It only calls the REST API.
- The **API layer** (FastAPI) validates input and calls the core modules.
- The **core layer** is plain Python: pure functions with no web or GUI code, so each module can be tested alone.
- A small **system layer** talks to the real Ubuntu machine (psutil, stress-ng, nice, cgroups).

This separation is what lets three people work in parallel with very few conflicts.

## 2. System Diagram

```
┌──────────────────────────────────────────────────────────────┐
│                  STREAMLIT DASHBOARD (frontend/)             │
│  Sidebar controls │ CPU │ Memory │ Metrics │ Compare │ Live  │
└───────────────────────────────┬──────────────────────────────┘
                                │  HTTP + JSON (requests)
┌───────────────────────────────▼──────────────────────────────┐
│                    FASTAPI BACKEND (api/)                    │
│  main.py + schemas.py (Insharah)                             │
│  routes_cpu.py (Ashweena) routes_memory.py (Insharah)        │
│  routes_metrics.py (Aiman)                                   │
└───────┬──────────────┬───────────────┬──────────────┬────────┘
        │              │               │              │
┌───────▼──────┐ ┌─────▼──────┐ ┌──────▼───────┐ ┌────▼────────┐
│ workloads.py │ │scheduler.py│ │memory_manager│ │ metrics.py  │
│   (Aiman)    │ │ (Ashweena) │ │ .py (Insharah)│ │  (Aiman)    │
└───────┬──────┘ └─────┬──────┘ └──────┬───────┘ └────┬────────┘
        └──────────────┴───────┬───────┴──────────────┘
                               │
                      ┌────────▼─────────┐
                      │   engine.py      │  memory-aware simulation
                      │   (Insharah)     │  (chains the modules)
                      └──────────────────┘

┌──────────────────────────────────────────────────────────────┐
│               REAL UBUNTU SYSTEM LAYER (core/)               │
│  system_monitor.py (Aiman): psutil, stress-ng                │
│  nice_demo.py (Ashweena): real process priorities            │
│  cgroup_demo.py (Insharah): real memory limits               │
└──────────────────────────────────────────────────────────────┘
```

## 3. Components

| Component | File(s) | Owner | Responsibility |
|---|---|---|---|
| Shared models | `core/models.py` | Insharah | `Process` dataclass and type aliases used by everyone |
| Workload generator | `core/workloads.py` | Aiman | Creates AI jobs from profiles |
| CPU scheduler | `core/scheduler.py` | Ashweena | FCFS, SJF, Priority, Round Robin; returns a timeline |
| Memory manager | `core/memory_manager.py` | Insharah | Fit strategies, fragmentation, compaction, paging |
| Metrics | `core/metrics.py` | Aiman | Computes performance numbers from timeline and processes |
| Engine | `core/engine.py` | Insharah | Memory-aware simulation; used by `/run` and `/compare` |
| System monitor | `core/system_monitor.py` | Aiman | Live CPU and RAM, stress-ng control |
| Nice demo | `core/nice_demo.py` | Ashweena | Real processes with different `nice` values |
| Cgroup demo | `core/cgroup_demo.py` | Insharah | Real process under a memory limit |
| Schemas | `api/schemas.py` | Insharah | Pydantic request and response models |
| App shell | `api/main.py` | Insharah | Creates app, includes routers, `/run`, `/compare`, `/health` |
| CPU router | `api/routes_cpu.py` | Ashweena | CPU endpoints and nice demo endpoint |
| Memory router | `api/routes_memory.py` | Insharah | Memory, paging, and cgroup endpoints |
| Metrics router | `api/routes_metrics.py` | Aiman | Workload, metrics, system live and stress endpoints |
| Dashboard shell | `frontend/app.py`, `frontend/api_client.py` | Insharah | Sidebar, tab layout, one function per API call |
| Tabs | `frontend/tabs/*.py` | one tab file per owner | Rendering of each tab |

## 4. Shared Data Contract

Everything is built on two simple structures. They are **frozen on Day 1**. Changing them later needs agreement from all three members.

### Process

```python
from dataclasses import dataclass

@dataclass
class Process:
    pid: int
    name: str            # "LLM-Serving-3"
    workload_type: str   # training | inference | preprocessing | llm | batch
    arrival: int         # arrival time (time units)
    burst: int           # CPU time needed
    memory_mb: int       # RAM needed
    priority: int        # 1 = highest
```

### Timeline segment

A CPU timeline is a **list of tuples** `(pid, start, end)` sorted by `start`. Idle gaps are simply gaps between segments.

```python
Segment = tuple[int, int, int]      # (pid, start, end)
Timeline = list[Segment]
```

In JSON, a segment is `{"pid": 1, "start": 0, "end": 4}`.

## 5. Module Interfaces

| Module | Function | Input | Output |
|---|---|---|---|
| `workloads` | `generate_workload(n, mix, seed=None)` | count, dict of type weights, optional seed | `list[Process]` |
| `scheduler` | `fcfs(procs)` | `list[Process]` | `Timeline` |
| `scheduler` | `sjf(procs, preemptive=False)` | `list[Process]` | `Timeline` |
| `scheduler` | `priority_scheduling(procs, preemptive=False)` | `list[Process]` | `Timeline` |
| `scheduler` | `round_robin(procs, quantum)` | `list[Process]`, int | `Timeline` |
| `scheduler` | `run_scheduler(name, procs, quantum=4, preemptive=False)` | algorithm name and options | `Timeline`; single entry point used by API and engine (a `SCHEDULERS` dict maps names to functions) |
| `memory_manager` | `allocate(procs, total_mb, strategy)` | processes, RAM, `first_fit`/`best_fit`/`worst_fit` | `MemoryResult` dict |
| `memory_manager` | `compact(memory_result)` | previous result | new `MemoryResult` |
| `memory_manager` | `simulate_paging(ref_string, frames, algorithm)` | list of page numbers, int, `fifo`/`lru`/`optimal` | paging result dict |
| `metrics` | `compute_metrics(procs, timeline)` | processes, timeline | metrics dict |
| `system_monitor` | `get_live_stats()` | none | stats dict |
| `system_monitor` | `start_stress(cpu, vm, vm_mb, seconds)` | ints | status dict |
| `system_monitor` | `stop_stress()` | none | status dict |
| `engine` | `run_simulation(procs, total_mb, fit, algorithm, quantum)` | see above | combined result dict |

### MemoryResult

```python
{
  "total_mb": 16384,
  "strategy": "best_fit",
  "blocks":      [{"pid": 1, "start": 0, "size": 6144}],      # allocated
  "free_blocks": [{"start": 6144, "size": 10240}],            # holes
  "waiting_pids": [4, 7],                                      # did not fit
  "used_mb": 6144,
  "free_mb": 10240,
  "largest_free_mb": 10240,
  "external_fragmentation_pct": 0.0,
  "utilization_pct": 37.5
}
```

`external_fragmentation_pct = (1 - largest_free / free_total) * 100` when `free_total > 0`, otherwise `0`.

### Metrics

```python
{
  "per_process": [{"pid": 1, "completion": 20, "turnaround": 20,
                   "waiting": 12, "response": 3}],
  "avg_waiting": 8.4, "avg_turnaround": 15.1, "avg_response": 3.2,
  "cpu_utilization_pct": 96.0, "throughput": 0.31,
  "makespan": 32, "context_switches": 14
}
```

## 6. API Endpoints

Base URL: `http://127.0.0.1:8000`. Interactive docs: `/docs`.

| Method | Path | Owner | Purpose |
|---|---|---|---|
| GET | `/api/health` | Insharah | Server check |
| POST | `/api/simulate/run` | Insharah | Full pipeline: generate, allocate, schedule, metrics |
| POST | `/api/compare` | Insharah | All algorithms on the same workload |
| POST | `/api/simulate/memory` | Insharah | Memory allocation for a given process list |
| POST | `/api/simulate/compact` | Insharah | Compaction of a memory result |
| POST | `/api/simulate/paging` | Insharah | Page replacement simulation |
| POST | `/api/demo/cgroup` | Insharah | Real memory-limit demo |
| POST | `/api/simulate/cpu` | Ashweena | One scheduling algorithm on a process list |
| POST | `/api/demo/nice` | Ashweena | Real `nice` priority demo |
| POST | `/api/workloads/generate` | Aiman | Generate AI jobs |
| POST | `/api/metrics` | Aiman | Metrics from processes and timeline |
| GET | `/api/system/live` | Aiman | Real CPU and RAM stats |
| POST | `/api/system/stress` | Aiman | Start stress-ng (limited) |
| POST | `/api/system/stress/stop` | Aiman | Stop stress-ng |

## 7. Main Data Flow: `POST /api/simulate/run`

```mermaid
sequenceDiagram
    participant UI as Streamlit
    participant API as FastAPI /run
    participant W as workloads
    participant E as engine
    participant M as memory_manager
    participant S as scheduler
    participant X as metrics

    UI->>API: SimulationRequest (jobs, mix, RAM, fit, algorithm, quantum)
    API->>W: generate_workload(n, mix, seed)
    W-->>API: list[Process]
    API->>E: run_simulation(procs, RAM, fit, algorithm, quantum)
    E->>M: allocate(procs, RAM, fit)
    M-->>E: MemoryResult (admitted, waiting)
    E->>S: run_scheduler(algorithm, admitted, quantum)
    S-->>E: Timeline
    E->>E: free memory of finished jobs, admit waiting jobs, repeat
    E->>X: compute_metrics(procs, timeline)
    X-->>E: metrics
    E-->>API: processes, memory, timeline, metrics
    API-->>UI: JSON response
    UI->>UI: draw Gantt, memory map, metric cards
```

## 8. Memory-Aware Engine (`engine.py`)

A plain scheduler assumes every job is already in RAM. The engine removes that assumption:

1. Sort jobs by arrival. Try to allocate memory for each job with the chosen fit strategy.
2. Jobs that do not fit go into a **memory wait queue** (state: blocked).
3. Schedule the admitted jobs with the chosen CPU algorithm.
4. When a job completes in the timeline, free its block, then try to admit waiting jobs. Their effective arrival becomes the time memory was freed.
5. Repeat until every job has finished or the wait queue can never be served (job needs more than total RAM; report it as `rejected`).

Result: CPU waiting time and memory behaviour influence each other, which is the realistic effect the project wants to show. Version 1 may implement this in rounds (admit, schedule, free, re-admit); a fully event-driven loop is a bonus.

## 9. Real System Layer

| Feature | How | Fallback if permissions are missing |
|---|---|---|
| Live stats | `psutil.cpu_percent`, `virtual_memory`, `swap_memory`, `getloadavg` | none needed |
| Load generation | `stress-ng --cpu N --vm M --vm-bytes X --timeout T` started with `subprocess` | skip the demo, show recorded screenshots |
| Priority demo | Start several CPU-bound Python processes pinned to one core, with different `nice` values, measure CPU time each received | run with equal nice and compare |
| Memory limit | `systemd-run --scope -p MemoryMax=300M python3 memhog.py` (may need `sudo`) | `resource.setrlimit(RLIMIT_AS, ...)` or `ulimit -v` |

Note: cgroup behaviour depends on the Ubuntu version and session setup. **Test on the lab machine on Day 1** so the plan can change early.

## 10. Technology Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ |
| OS | Ubuntu Desktop |
| API | FastAPI, Uvicorn, Pydantic |
| GUI | Streamlit |
| Charts | Plotly |
| Data | Pandas |
| Real stats | psutil |
| Load tool | stress-ng |
| HTTP client | requests |
| Tests | pytest |
| VCS | Git and GitHub |
| Env | venv and `requirements.txt` |

## 11. Folder Structure

```
ai-workload-simulator/
├── api/
│   ├── __init__.py
│   ├── main.py              # Insharah: app, /run, /compare, /health
│   ├── schemas.py           # Insharah: Pydantic models
│   ├── routes_cpu.py        # Ashweena
│   ├── routes_memory.py     # Insharah
│   └── routes_metrics.py    # Aiman
├── core/
│   ├── __init__.py
│   ├── models.py            # Insharah: Process, Segment
│   ├── workloads.py         # Aiman
│   ├── scheduler.py         # Ashweena
│   ├── memory_manager.py    # Insharah
│   ├── metrics.py           # Aiman
│   ├── engine.py            # Insharah
│   ├── system_monitor.py    # Aiman
│   ├── nice_demo.py         # Ashweena
│   └── cgroup_demo.py       # Insharah
├── frontend/
│   ├── app.py               # Insharah: sidebar and tab layout
│   ├── api_client.py        # Insharah: one function per endpoint
│   └── tabs/
│       ├── cpu_tab.py       # Ashweena
│       ├── memory_tab.py    # Insharah
│       ├── metrics_tab.py   # Aiman
│       ├── compare_tab.py   # Insharah
│       └── live_tab.py      # Aiman
├── tests/
│   ├── test_scheduler.py    # Ashweena
│   ├── test_memory.py       # Insharah
│   ├── test_workloads.py    # Aiman
│   ├── test_metrics.py      # Aiman
│   └── test_api.py          # Insharah
├── docs/
│   ├── scheduling_notes.md  # Ashweena
│   └── report.md            # Aiman
├── README.md                # Insharah
├── requirements.txt
└── .gitignore
```

## 12. Error Handling

| Situation | Behaviour |
|---|---|
| Invalid input (negative RAM, unknown algorithm, quantum below 1) | HTTP 422 from Pydantic with a clear message |
| Job needs more RAM than the total | Job is returned in `rejected`, simulation continues |
| Real demo not permitted | HTTP 200 with `{"available": false, "reason": "..."}` so the GUI shows a friendly note |
| stress-ng not installed | Same pattern as above |
| Backend not running | Dashboard shows a banner "Backend not reachable. Start it with `uvicorn api.main:app --reload`" |

## 13. Testing Strategy

| Level | What | Who |
|---|---|---|
| Unit | Every algorithm against a hand-calculated example | Each owner |
| Contract | `Process`, `Timeline`, and `MemoryResult` shapes | Insharah |
| API | Each endpoint via FastAPI `TestClient` | Each owner for their routes |
| Manual | Full demo run on the lab machine | All, on Day 5 |

Run all tests with `pytest -q`.

## 14. How to Run

```bash
source venv/bin/activate
uvicorn api.main:app --reload        # terminal 1, docs at http://127.0.0.1:8000/docs
streamlit run frontend/app.py        # terminal 2
```

## 15. Design Decisions

| Decision | Reason |
|---|---|
| Separate API and GUI | Parallel work, and the `/docs` page makes a strong demo |
| Pure functions in `core/` | Easy to test, easy to explain in viva |
| Timeline as tuples | Simple for beginners, easy to turn into a Gantt chart |
| Seeded random workloads | Same scenario can be repeated on demo day |
| One owner per file | Avoids merge conflicts |
| Real-system features optional | Lab permissions are unknown |
