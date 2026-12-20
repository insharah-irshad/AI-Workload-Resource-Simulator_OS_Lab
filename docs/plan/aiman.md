# Syeda Aiman Sarfaraz: Workloads, Metrics, and Live System

**Pillar:** AI workload generator + performance metrics + real system monitor + Metrics and Live tabs + project report

You own **what the simulation runs on** (the AI jobs), **how results are measured** (metrics), and **what the real machine is doing** (live stats and stress tests). Your report documents the whole project.

## 1. Your Deliverables

| Area | File | Notes |
|---|---|---|
| Workloads | `core/workloads.py` | Generates AI jobs from profiles |
| Metrics | `core/metrics.py` | Waiting, turnaround, response, utilization, throughput |
| Real system | `core/system_monitor.py` | Live CPU and RAM with psutil, stress-ng control |
| API | `api/routes_metrics.py` | workloads, metrics, system live, stress endpoints |
| GUI | `frontend/tabs/metrics_tab.py`, `frontend/tabs/live_tab.py` | Two tabs |
| Tests | `tests/test_workloads.py`, `tests/test_metrics.py` | |
| Docs | `docs/report.md` | Full project report |
| Slides | Workloads, metrics, results sections, and final slide deck assembly | About 3.5 minutes |

Your branch: `feature/workloads-aiman`.

## 2. The Contract (do not change it)

```python
from dataclasses import dataclass

@dataclass
class Process:
    pid: int
    name: str            # "Inference-2"
    workload_type: str   # training | inference | preprocessing | llm | batch
    arrival: int
    burst: int
    memory_mb: int
    priority: int        # 1 = highest
```

A timeline is a list of `(pid, start, end)` tuples, for example `[(1, 0, 5), (2, 5, 8)]`.

## 3. Workload Generator (`core/workloads.py`)

### Profiles

| Type | Burst range | Memory range (MB) | Priority |
|---|---|---|---|
| `training` | 40 to 80 | 4096 to 8192 | 4 |
| `inference` | 2 to 8 | 512 to 1536 | 1 |
| `preprocessing` | 10 to 25 | 1024 to 2048 | 3 |
| `llm` | 25 to 50 | 6144 to 10240 | 2 |
| `batch` | 10 to 20 | 256 to 1024 | 4 |

Keep these in one dictionary at the top of the file, for example:

```python
PROFILES = {
    "training":      {"burst": (40, 80), "memory": (4096, 8192),  "priority": 4},
    "inference":     {"burst": (2, 8),   "memory": (512, 1536),   "priority": 1},
    ...
}
```

### `generate_workload(n, mix, seed=None, max_arrival=20) -> list[Process]`

1. Validate: `n` between 1 and 100, `mix` has known types, at least one weight above 0.
2. Create `rng = random.Random(seed)`. Use this object everywhere, not the global `random`, so the same seed always gives the same workload.
3. Turn the mix weights into job counts that add up to exactly `n` (use the largest-remainder method: floor each share, then give leftover jobs to the biggest fractional parts).
4. For each job pick burst and memory randomly inside its range. Round memory to a multiple of 64 MB so the numbers look clean.
5. Pick `arrival` randomly in `0 .. max_arrival`.
6. Sort jobs by `(arrival, type)` and assign `pid = 1..n` in that order.
7. Name jobs `"<Type>-<counter>"` such as `Inference-3`.

### Tests (`tests/test_workloads.py`)

- Same seed gives identical output; different seeds differ.
- The number of jobs is exactly `n` for several mixes (for example n=7 with weights 1:1:1).
- Every burst, memory, and priority is inside its profile.
- pids are unique and start at 1.
- Invalid mix or `n=0` raises `ValueError`.

## 4. Metrics (`core/metrics.py`)

### `compute_metrics(processes, timeline) -> dict`

Output shape (from `architecture.md`):

```python
{
  "per_process": [{"pid": 1, "completion": 5, "turnaround": 5, "waiting": 0, "response": 0}],
  "avg_waiting": 5.75, "avg_turnaround": 11.25, "avg_response": 5.75,
  "cpu_utilization_pct": 100.0, "throughput": 0.1818,
  "makespan": 22, "context_switches": 3
}
```

Formulas:

| Metric | Formula |
|---|---|
| completion | `end` of the last segment of that pid |
| turnaround | completion minus arrival |
| waiting | turnaround minus burst |
| response | `start` of the first segment minus arrival |
| makespan | last end minus the smallest arrival |
| cpu_utilization_pct | sum of all segment lengths divided by (last end minus first start), times 100 |
| throughput | number of finished jobs divided by makespan |
| context_switches | number of times the pid changes between consecutive segments |

Rules:
- Only count processes that appear in the timeline. Jobs that never ran (rejected for memory) are skipped.
- Handle an empty timeline: return zeros, not an error.
- Round averages to 2 decimals.
- Do not modify the inputs.

### Worked example for your test

Jobs: P1 (arrival 0, burst 5), P2 (1, 3), P3 (2, 8), P4 (3, 6). FCFS timeline: `[(1,0,5), (2,5,8), (3,8,16), (4,16,22)]`.

| pid | completion | turnaround | waiting | response |
|---|---|---|---|---|
| 1 | 5 | 5 | 0 | 0 |
| 2 | 8 | 7 | 4 | 4 |
| 3 | 16 | 14 | 6 | 6 |
| 4 | 22 | 19 | 13 | 13 |

Averages: waiting 5.75, turnaround 11.25, response 5.75. CPU utilization 100.0, makespan 22, context switches 3, throughput 4 / 22 = 0.18.

### More tests

- A timeline with an idle gap (job 1 runs 0 to 2, job 2 runs 10 to 12): utilization is `4 / 12 * 100`, about 33.33.
- Round Robin timeline from Ashweena's example (when her code is ready): average waiting 9.75.
- A job that never runs is skipped.
- Empty timeline returns zeros.

## 5. System Monitor (`core/system_monitor.py`)

### `get_live_stats() -> dict`

```python
{
  "cpu_percent": 37.5,
  "per_core": [30.0, 45.0, 28.0, 47.0],
  "ram_total_mb": 15900, "ram_used_mb": 6200, "ram_percent": 39.0,
  "swap_percent": 0.0,
  "load_avg": [0.8, 0.6, 0.5],
  "stress_running": false
}
```

Use `psutil.cpu_percent(interval=0.5, percpu=True)`, `psutil.virtual_memory()`, `psutil.swap_memory()`, and `os.getloadavg()`. Convert bytes to MB with integer division.

### `start_stress(cpu, vm, vm_mb, seconds) -> dict` and `stop_stress() -> dict`

Command:

```bash
stress-ng --cpu 2 --vm 1 --vm-bytes 512M --timeout 20s
```

Run it with `subprocess.Popen` and keep the handle in a module-level variable.

**Safety limits (mandatory, because this runs on a shared lab machine):**

| Parameter | Limit |
|---|---|
| CPU workers | 0 to 4 |
| Memory workers | 0 to 2 |
| Total memory used | at most 50% of total RAM |
| Duration | 1 to 60 seconds |
| Concurrent runs | only one at a time |

Behaviour:
- If `shutil.which("stress-ng")` is `None`, return `{"available": false, "reason": "stress-ng is not installed"}`.
- Reject values over the limits with `ValueError`.
- `stop_stress` terminates the process if running; it is safe to call when nothing is running.
- Always pass `--timeout` so the load stops by itself.

### Tests

Test the pure logic only (limit checks, MB conversion). Do not run stress-ng inside automated tests.

## 6. API (`api/routes_metrics.py`)

Use `APIRouter(prefix="/api")`.

| Endpoint | Request | Response |
|---|---|---|
| `POST /api/workloads/generate` | `{"num_jobs": 10, "mix": {"inference": 4, "training": 1}, "seed": 42}` | `{"processes": [...]}` |
| `POST /api/metrics` | `{"processes": [...], "timeline": [{"pid":1,"start":0,"end":5}]}` | Metrics dict |
| `GET /api/system/live` | none | live stats |
| `POST /api/system/stress` | `{"cpu": 2, "vm": 1, "vm_mb": 512, "seconds": 20}` | status |
| `POST /api/system/stress/stop` | none | status |

Convert `ValueError` into HTTP 422 with the message. Convert the timeline between the JSON form (`{"pid","start","end"}`) and the tuple form inside the router.

## 7. GUI Tabs

### Metrics tab (`frontend/tabs/metrics_tab.py`, `render(result)`)

- Four cards using `st.metric`: average waiting, average turnaround, CPU utilization, throughput.
- Table of per-process metrics with the workload type and name added.
- Bar chart: average waiting time **per workload type**. This is the most interesting chart because it shows that inference jobs suffer under FCFS.
- Small note listing jobs that waited for memory or were rejected.

### Live System tab (`frontend/tabs/live_tab.py`, `render()`)

- Refresh button and an auto-refresh checkbox (use `st.rerun` with `time.sleep(2)` only while the box is checked).
- CPU and RAM gauges (`plotly.graph_objects.Indicator`), per-core bar chart, swap and load average.
- Rolling CPU line chart of the last 60 samples in `st.session_state`.
- Stress panel with sliders, Start and Stop, and a warning message about machine load.

## 8. Report (`docs/report.md`)

Structure:

1. Title page: project name, course, group members, date.
2. Abstract (about 150 words).
3. Introduction and problem statement.
4. Background: CPU scheduling, memory allocation, fragmentation, paging, AI workload behaviour.
5. System design: architecture diagram and module list (copy from `architecture.md`).
6. Implementation: one subsection per member's module.
7. Experiments and results: tables and screenshots for scenarios A to F (see `design.md`, section 8).
8. Discussion: which algorithm is best for which workload.
9. Limitations and future work (GPU simulation, more algorithms, real kernel tracing).
10. Conclusion.
11. References.

Ask Ashweena and Insharah for their sections' key points, and write the report in one consistent style.

## 9. Slides

You assemble the final deck. Ask Ashweena and Insharah for their slides by Day 5. Keep slides visual: charts and screenshots, short titles, max 5 bullet points. Your parts: AI workload types table, metric definitions with one worked example, and the comparison results.

## 10. Daily Plan

| Day | Tasks |
|---|---|
| 1 | Setup (clone, venv, branch), read `design.md`, write the `PROFILES` dictionary |
| 2 | `generate_workload` and its tests; push and open your first pull request |
| 3 | `compute_metrics` with tests; `get_live_stats`; `routes_metrics.py` |
| 4 | `metrics_tab.py` and `live_tab.py`; stress-ng control with limits |
| 5 | Test on the lab machine; polish both tabs; start the report |
| 6 | Finish report, assemble slides, rehearsal |

If you are stuck for more than 30 minutes, message Insharah. Small questions are better asked early.

## 11. Your Presentation Part (about 3.5 minutes)

1. The five AI workload types and why they behave differently (table).
2. Which metrics we measure and what each one means (one example with numbers).
3. Results: the comparison charts from the Compare and Metrics tabs.
4. The Live System tab: show real CPU and RAM and (if tested) a short stress-ng load.

## 12. Viva Questions to Prepare

1. Why do AI training and inference need different scheduling treatment?
2. How do you generate a repeatable workload? What does the seed do?
3. Define waiting time, turnaround time, and response time. Which one matters most for inference?
4. How is CPU utilization calculated, and when is it below 100%?
5. What is throughput?
6. What is a context switch and how do you count it from a timeline?
7. What does `psutil` read and where does Linux get this data from? (Hint: `/proc`.)
8. What does stress-ng do? Why did you set limits?
9. What is the difference between the real CPU % shown in the Live tab and the simulated CPU utilization?
10. Looking at your results, which algorithm would you recommend for a mixed AI server? Why?

## 13. Definition of Done

- [ ] `generate_workload` is deterministic and passes tests.
- [ ] `compute_metrics` matches the worked example exactly.
- [ ] Live stats work; stress-ng starts, stops, and respects the limits.
- [ ] All five endpoints work from `/docs`.
- [ ] Metrics and Live tabs render.
- [ ] Report and slides finished.
- [ ] Pull request merged; you can explain every line of your code.
