# Ashweena Khurram: CPU Scheduling

**Pillar:** CPU scheduling algorithms + real priority demo + CPU dashboard tab + algorithm notes

You own everything about **who runs on the CPU and when**. Your code takes a list of jobs and returns a timeline. Insharah's engine and Aiman's metrics use your output, so the format must be exact.

## 1. Your Deliverables

| Area | File | Notes |
|---|---|---|
| Algorithms | `core/scheduler.py` | FCFS, SJF, Priority, Round Robin (+ preemptive SJF and Priority) |
| Real demo | `core/nice_demo.py` | Real Linux processes with different `nice` values |
| API | `api/routes_cpu.py` | `/api/simulate/cpu`, `/api/demo/nice` |
| GUI | `frontend/tabs/cpu_tab.py` | Gantt chart, job table, nice demo |
| Tests | `tests/test_scheduler.py` | Hand-calculated examples (given below) |
| Docs | `docs/scheduling_notes.md` | Explanation of each algorithm with an example |
| Slides | CPU scheduling section | About 3 minutes |

Your branch: `feature/cpu-ashweena`.

## 2. The Contract (do not change it)

**Input:** a list of `Process` objects (from `core/models.py`):

```python
Process(pid, name, workload_type, arrival, burst, memory_mb, priority)
```

You only use `pid`, `arrival`, `burst`, and `priority`.

**Output:** a **timeline**, which is a list of tuples `(pid, start, end)` sorted by `start`.

```python
[(1, 0, 5), (2, 5, 8), (3, 8, 16), (4, 16, 22)]
```

Rules:
- **Never modify the input list.** Work on a copy.
- If the CPU is idle, time jumps to the next arrival (leave a gap in the timeline).
- When the same process runs in two consecutive time units, merge them into one segment.
- Lower `priority` number means higher priority.
- Break ties with arrival time first, then pid.

## 3. Functions to Write (`core/scheduler.py`)

```python
def fcfs(processes: list[Process]) -> Timeline: ...
def sjf(processes: list[Process], preemptive: bool = False) -> Timeline: ...
def priority_scheduling(processes: list[Process], preemptive: bool = False) -> Timeline: ...
def round_robin(processes: list[Process], quantum: int = 4) -> Timeline: ...

SCHEDULERS = {
    "fcfs": fcfs,
    "sjf": sjf,
    "priority": priority_scheduling,
    "round_robin": round_robin,
}

def run_scheduler(name: str, processes, quantum: int = 4, preemptive: bool = False) -> Timeline:
    """Single entry point used by the engine and the API.
    Raises ValueError for unknown names or quantum < 1."""
```

`run_scheduler` is important: Insharah's engine and the API only call this function, so they do not need to know each algorithm's arguments.

### Suggested order

1. `fcfs` (easiest, gets the structure working).
2. `sjf` non-preemptive.
3. `priority_scheduling` non-preemptive (copy of SJF with a different key).
4. `round_robin`.
5. Preemptive `sjf` (SRTF) and preemptive `priority_scheduling`.
6. `run_scheduler`.

## 4. Algorithm Notes

Full pseudocode is in `design.md`, section 7. Key points:

- **FCFS:** run in arrival order. Easy, but causes the **convoy effect**: short jobs wait behind a long one (an inference request stuck behind a training job).
- **SJF:** choose the ready job with the smallest burst. Lowest average waiting time, but long jobs can starve.
- **Priority:** choose the ready job with the best priority number. Training and batch jobs may **starve**; mention aging in your notes.
- **Round Robin:** each job gets at most `quantum` time units, then goes to the back of the queue. Good response time, more context switches. A very large quantum behaves like FCFS; a very small one wastes time switching.
- **Round Robin queue rule (important):** jobs that arrive during a time slice go into the queue **before** the job that was just preempted. Write this in a comment. Without it, your results will not match the textbook.

## 5. Worked Example (use it in your tests)

Jobs (all numbers are exact; use them as your first test):

| pid | arrival | burst | priority |
|---|---|---|---|
| 1 | 0 | 5 | 2 |
| 2 | 1 | 3 | 3 |
| 3 | 2 | 8 | 1 |
| 4 | 3 | 6 | 4 |

Expected timelines:

| Algorithm | Timeline | Average waiting time |
|---|---|---|
| FCFS | (1,0,5) (2,5,8) (3,8,16) (4,16,22) | 5.75 |
| SJF (non-preemptive) | (1,0,5) (2,5,8) (4,8,14) (3,14,22) | 5.25 |
| SJF preemptive (SRTF) | (1,0,1) (2,1,4) (1,4,8) (4,8,14) (3,14,22) | 5.00 |
| Priority (non-preemptive) | (1,0,5) (3,5,13) (2,13,16) (4,16,22) | 7.00 |
| Round Robin, quantum 2 | (1,0,2) (2,2,4) (3,4,6) (1,6,8) (4,8,10) (2,10,11) (3,11,13) (1,13,14) (4,14,16) (3,16,18) (4,18,20) (3,20,22) | 9.75 |

Check these by hand once yourself. If your code differs, find out whether the code or the table is wrong, and tell Insharah if you find a mistake in the table.

### Tests to write (`tests/test_scheduler.py`)

- The five timelines above.
- Input list is unchanged after the call.
- An idle gap: one job arriving at time 0 with burst 2 and another at time 10 gives a gap from 2 to 10.
- Total of segment lengths equals total burst time (for every algorithm).
- Round Robin with quantum 1000 equals FCFS.
- `run_scheduler("unknown", ...)` raises `ValueError`.
- A single job; an empty list returns `[]`.

## 6. Real Demo: `nice` Priorities (`core/nice_demo.py`)

Goal: show that the real Linux scheduler also gives more CPU time to higher-priority processes.

How it works:

1. Start 3 Python subprocesses that run a busy loop.
2. Pin all three to **one CPU core** (`os.sched_setaffinity(0, {0})`) so they must compete.
3. Give them nice values 0, 5, and 10 (`os.nice(n)` inside `preexec_fn`). A normal user can only **increase** nice, so use values 0 or higher.
4. Let them run for a fixed time (default 5 seconds, maximum 10).
5. Read each process's CPU time with `psutil.Process(pid).cpu_times()`.
6. Terminate all processes (always, even if an error happens, use `try/finally`).
7. Return a list: `[{"nice": 0, "cpu_seconds": 2.9, "share_pct": 58.0}, ...]`.

Expected result: the process with nice 0 gets the largest share. Exact numbers vary from run to run, so say "roughly" in the presentation.

If the machine has a single core or pinning fails, return `{"available": false, "reason": "..."}`.

## 7. API (`api/routes_cpu.py`)

Use `APIRouter(prefix="/api")`. Reuse Pydantic models from `api/schemas.py` (ask Insharah if one is missing).

| Endpoint | Request | Response |
|---|---|---|
| `POST /api/simulate/cpu` | `{"processes": [...], "algorithm": "round_robin", "quantum": 4, "preemptive": false}` | `{"timeline": [{"pid":1,"start":0,"end":2}], "context_switches": 11}` |
| `POST /api/demo/nice` | `{"seconds": 5}` | list as above |

Return HTTP 422 for unknown algorithms or invalid quantum (convert `ValueError` into `HTTPException(status_code=422, detail=str(e))`).

Test each endpoint in the `/docs` page first, then add `TestClient` tests.

## 8. GUI Tab (`frontend/tabs/cpu_tab.py`)

Expose `render(result: dict)`.

- **Gantt chart** using Plotly (`px.timeline` or horizontal bars with `go.Bar`). One row per job, colour from `frontend/colors.py`, hover shows start, end, and burst.
- Job table with `st.dataframe`.
- Text line with algorithm name, quantum, and number of context switches.
- Expander "Real priority demo": button, spinner, result bar chart of CPU share per nice value.

Tip: Plotly timelines need datetimes. A simple trick is to draw bars with `go.Bar(base=start, x=duration, y=name, orientation="h")`, which works with plain numbers.

## 9. Documentation: `docs/scheduling_notes.md`

For each algorithm write: idea in two lines, when it is good, when it is bad, a small worked example with the Gantt in text form, and what happens with AI workloads (for example "inference jobs wait behind training under FCFS"). Add one table comparing all four. This also becomes the basis for your slides.

## 10. Daily Plan

| Day | Tasks |
|---|---|
| 1 | Setup (clone, venv, branch), read `design.md`, write FCFS and its test |
| 2 | SJF, Priority, tests; push and open first pull request |
| 3 | Round Robin and preemptive versions, `run_scheduler`, all tests passing; `routes_cpu.py` |
| 4 | `cpu_tab.py`, connect with the dashboard; start `nice_demo.py` |
| 5 | Finish nice demo, polish, test on the lab machine, write `scheduling_notes.md` |
| 6 | Slides, rehearsal |

If you are stuck for more than 30 minutes, message Insharah. Small questions are better asked early.

## 11. Your Presentation Part (about 3 minutes plus the conclusion)

1. Why CPU scheduling matters for AI jobs (training vs inference).
2. Show the Gantt charts for FCFS and Round Robin on the same workload (scenario A).
3. Explain average waiting time and response time with one example.
4. Optional: run the nice demo live.
5. Say the final conclusion of the project together with Aiman.

## 12. Viva Questions to Prepare

1. What is the difference between preemptive and non-preemptive scheduling?
2. What is the convoy effect? Show it in your Gantt chart.
3. Why does SJF give the lowest average waiting time? What is its problem?
4. What is starvation? How does aging fix it?
5. How does the time quantum change Round Robin behaviour?
6. What is a context switch and why is it expensive?
7. How are waiting time, turnaround time, and response time different?
8. Walk through your Round Robin code. Where do new arrivals enter the queue?
9. What does `nice` do in Linux? Why can a normal user not lower it?
10. Which algorithm would you choose for a server with many inference requests and a few training jobs? Why?

## 13. Definition of Done

- [ ] All four algorithms plus preemptive variants pass the tests above.
- [ ] `run_scheduler` works and validates input.
- [ ] `/api/simulate/cpu` works from `/docs`.
- [ ] CPU tab shows the Gantt chart for any workload.
- [ ] Nice demo works, or fails with a friendly message.
- [ ] Notes document written.
- [ ] Pull request merged; you can explain every line of your code.
