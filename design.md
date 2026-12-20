# Design: AI Workload Resource Simulator

This document covers the **user interface design**, **data formats**, **algorithm design**, and **demo scenarios**. The system structure is in `architecture.md`.

## 1. Design Principles

1. **Show, don't tell.** Every OS decision becomes a visual (Gantt chart, memory bar, chart).
2. **Same workload, different policy.** Comparisons always use the same seed so differences come from the algorithm only.
3. **Three clicks to a result.** Defaults are sensible so the user can press Run immediately.
4. **Consistent colours.** One colour per AI workload type, used in every chart.
5. **Friendly failures.** Missing permissions or an offline backend show a message, never a stack trace.

## 2. Dashboard Layout

```
┌───────────────┬──────────────────────────────────────────────────────┐
│ SIDEBAR       │  AI Workload Resource Simulator                      │
│               │  ┌──────┬────────┬─────────┬─────────┬────────────┐  │
│ Workload      │  │ CPU  │ Memory │ Metrics │ Compare │ Live System│  │
│  jobs  [10]   │  └──────┴────────┴─────────┴─────────┴────────────┘  │
│  mix sliders  │                                                      │
│  seed  [42]   │   (content of the selected tab)                      │
│               │                                                      │
│ CPU           │   ┌────────────────────────────────────────────┐     │
│  algorithm ▾  │   │  Gantt chart / memory map / charts         │     │
│  quantum [4]  │   └────────────────────────────────────────────┘     │
│               │                                                      │
│ Memory        │   ┌───────┐ ┌───────┐ ┌───────┐ ┌───────┐            │
│  RAM [16 GB]  │   │ Cards │ │ Cards │ │ Cards │ │ Cards │            │
│  fit ▾        │   └───────┘ └───────┘ └───────┘ └───────┘            │
│               │                                                      │
│ [▶ Run]       │                                                      │
└───────────────┴──────────────────────────────────────────────────────┘
```

### Sidebar controls

| Section | Control | Type | Default | Range |
|---|---|---|---|---|
| Workload | Number of jobs | slider | 10 | 3 to 50 |
| Workload | Mix: training, inference, preprocessing, llm, batch | 5 number inputs (weights) | 1, 4, 2, 1, 2 | 0 to 10 |
| Workload | Random seed | number input | 42 | any int |
| CPU | Algorithm | select | Round Robin | FCFS, SJF, Priority, Round Robin |
| CPU | Preemptive (SJF and Priority) | checkbox | off | |
| CPU | Time quantum | slider (only for RR) | 4 | 1 to 20 |
| Memory | Total RAM (GB) | slider | 16 | 4 to 64 |
| Memory | Fit strategy | select | Best Fit | First, Best, Worst |
| Action | Run Simulation | button | | |

The latest result is kept in `st.session_state` so switching tabs does not rerun the simulation.

## 3. Tab Specifications

### Tab 1: CPU Timeline (Ashweena)

- **Gantt chart** (Plotly timeline): x axis is time, one row per job, bar colour by workload type, hover shows start, end, and burst.
- Table of jobs: pid, name, type, arrival, burst, priority, memory.
- Info line: "Algorithm: Round Robin, quantum 4, 14 context switches".
- Section "Real priority demo": button "Run nice demo", result bar chart of CPU time per process with its nice value.

### Tab 2: Memory Map (Insharah)

- **Memory bar**: one horizontal bar of total RAM, allocated blocks coloured by workload type with pid label, free holes in light grey with size label.
- Cards: used MB, free MB, largest free block, external fragmentation %.
- List "Waiting for memory": jobs that did not fit, with their size.
- Button **Compact memory** shows the bar before and after.
- Expander **Paging simulator**: reference string input, frames slider, algorithm select, results as a table of steps (page, frames, hit or fault) and a fault counter.
- Expander **Real memory limit demo (cgroup)**: button and output text.

### Tab 3: Metrics (Aiman)

- Four metric cards: average waiting, average turnaround, CPU utilization, throughput.
- Per-process table with waiting, turnaround, response time, sortable.
- Bar chart: waiting time per job grouped by workload type (shows who suffers).

### Tab 4: Compare (Insharah)

- Button "Compare all algorithms" runs `/api/compare` for the current workload and settings.
- Grouped bar charts: average waiting, turnaround, response for FCFS, SJF, Priority, RR.
- Second chart: external fragmentation for First, Best, Worst Fit.
- A short auto-generated text: "Lowest average waiting time: SJF (6.2). Highest CPU utilization: ...".

### Tab 5: Live System (Aiman)

- Gauges for CPU % and RAM %; per-core bar chart; swap and load average.
- Refresh button and an "Auto refresh every 2 seconds" toggle.
- Stress panel: sliders (CPU workers 0 to 4, memory workers 0 to 2, memory per worker, duration up to 60 seconds), Start and Stop buttons, with a visible warning that the lab machine will become busy.
- Rolling line chart of CPU % over the last 60 seconds (kept in session state).

## 4. Visual Style

| Item | Choice |
|---|---|
| Theme | Streamlit light or dark theme (works in both) |
| Font | Streamlit default |
| Charts | Plotly with the colour map below |
| Spacing | `st.columns` for cards, `st.expander` for advanced options |

### Workload colour map

| Type | Colour | Hex |
|---|---|---|
| training | purple | `#7C3AED` |
| inference | green | `#10B981` |
| preprocessing | amber | `#F59E0B` |
| llm | red | `#EF4444` |
| batch | blue | `#3B82F6` |
| free memory | light grey | `#E5E7EB` |
| idle CPU | grey | `#9CA3AF` |

Keep the map in one place (`frontend/colors.py`) so every tab uses the same colours.

## 5. UI States

| State | What the user sees |
|---|---|
| Before first run | Info box: "Choose settings in the sidebar and press Run" |
| Running | `st.spinner("Simulating...")` |
| Success | Charts and cards |
| Validation error | Red box with the message from the API |
| Backend offline | Banner with the command to start it |
| Real demo unavailable | Yellow box with the reason (for example "systemd-run needs sudo") |

## 6. API Examples

### `POST /api/simulate/run`

Request:

```json
{
  "num_jobs": 10,
  "mix": {"training": 1, "inference": 4, "preprocessing": 2, "llm": 1, "batch": 2},
  "seed": 42,
  "total_ram_mb": 16384,
  "fit": "best_fit",
  "algorithm": "round_robin",
  "quantum": 4,
  "preemptive": false
}
```

Response:

```json
{
  "processes": [
    {"pid": 1, "name": "Inference-1", "workload_type": "inference",
     "arrival": 0, "burst": 5, "memory_mb": 900, "priority": 1}
  ],
  "memory":   { "...MemoryResult..." },
  "timeline": [{"pid": 1, "start": 0, "end": 4}, {"pid": 2, "start": 4, "end": 8}],
  "metrics":  { "...Metrics..." },
  "waiting_for_memory": [7],
  "rejected": []
}
```

### `POST /api/compare`

Request: the same fields as `/run` except `algorithm` and `fit`, plus `"algorithms": ["fcfs","sjf","priority","round_robin"]` and `"fits": ["first_fit","best_fit","worst_fit"]`.

Response:

```json
{
  "cpu": {
    "fcfs":        {"avg_waiting": 21.4, "avg_turnaround": 31.0, "avg_response": 21.4, "cpu_utilization_pct": 100.0},
    "round_robin": {"avg_waiting": 14.8, "avg_turnaround": 24.4, "avg_response": 3.1,  "cpu_utilization_pct": 100.0}
  },
  "memory": {
    "first_fit": {"external_fragmentation_pct": 18.0, "waiting_pids": [7]},
    "best_fit":  {"external_fragmentation_pct": 9.0,  "waiting_pids": []}
  }
}
```

(The numbers above are placeholders to show the shape, not real results.)

### `POST /api/simulate/paging`

```json
{"reference_string": [1,2,3,4,1,2,5,1,2,3,4,5], "frames": 3, "algorithm": "fifo"}
```

```json
{"algorithm": "fifo", "frames": 3, "faults": 9, "hits": 3, "fault_rate": 0.75,
 "steps": [{"page": 1, "frames": [1, null, null], "fault": true}]}
```

### Error response

```json
{"detail": "total_ram_mb must be at least 1024"}
```

## 7. Algorithm Design

Processes are sorted by `(arrival, pid)` before every algorithm so results are deterministic. If the CPU is idle and the next job has not arrived, time jumps to the next arrival.

### FCFS

```
time = 0
for p in sorted by arrival:
    start = max(time, p.arrival)
    end = start + p.burst
    add (p.pid, start, end)
    time = end
```

### SJF (non-preemptive)

```
time = 0; remaining = all processes
while remaining:
    ready = [p for p in remaining if p.arrival <= time]
    if none ready: time = min(arrival in remaining); continue
    p = ready with smallest burst (tie: earlier arrival, then pid)
    run p for its full burst; remove p
```

### SJF preemptive (SRTF)

At each time unit (or each arrival or completion event), run the ready process with the shortest remaining time. Merge consecutive units of the same pid into one segment.

### Priority

Same as SJF but pick the ready process with the lowest priority number. Preemptive version re-checks on each arrival. Note for the report: low-priority jobs (training, batch) can **starve**; mention aging as a fix.

### Round Robin

```
queue = []; time = 0; i = 0 (index into arrivals sorted)
remaining[pid] = burst
add arrived processes to queue
while queue or unarrived:
    if queue empty: time = next arrival; enqueue it; continue
    p = queue.pop(0)
    run = min(quantum, remaining[p])
    add (p.pid, time, time + run); time += run; remaining[p] -= run
    enqueue processes that arrived up to `time`   # BEFORE re-queuing p
    if remaining[p] > 0: queue.append(p)
```

Rule: processes that arrive during a time slice are queued **before** the pre-empted process is placed at the back. State this rule in the code comments.

### First Fit, Best Fit, Worst Fit

Memory is a list of holes `(start, size)` sorted by start, initially `[(0, total)]`.

```
for p in jobs in arrival order:
    candidates = [h for h in holes if h.size >= p.memory_mb]
    if none: add p to waiting_pids; continue
    first: candidates[0]  (lowest address)
    best:  candidate with smallest size
    worst: candidate with largest size
    allocate at hole.start; shrink or remove the hole
```

When freeing a block, merge it with adjacent holes (coalescing).

### Compaction

Slide all allocated blocks to address 0 in their current order and create one hole at the end. External fragmentation becomes 0. Report how many MB were moved.

### Page replacement

| Algorithm | Victim choice |
|---|---|
| FIFO | page that has been in memory the longest |
| LRU | page whose last use is the oldest |
| Optimal | page whose next use is farthest in the future (or never) |

Each step records the page, the frame contents, and whether it was a fault. Fault rate is `faults / len(reference_string)`.

### Metric formulas

| Metric | Formula |
|---|---|
| Completion time | time of the last segment of the job |
| Turnaround | completion minus arrival |
| Waiting | turnaround minus burst |
| Response | first start time minus arrival |
| CPU utilization | sum of segment lengths divided by (last end minus first start), times 100 |
| Throughput | number of jobs divided by makespan |
| Makespan | last end minus first arrival |
| Context switches | number of times the running pid changes between consecutive segments |

## 8. Demo Scenarios

Each scenario uses a fixed seed so it can be repeated on presentation day. Pick the actual seed values after testing and write them in the README.

| # | Scenario | Setup | Message |
|---|---|---|---|
| A | **Convoy effect** | Mix with 2 training jobs and many inference jobs; run FCFS, then Round Robin | In FCFS inference requests wait behind a long training job; RR gives fast response |
| B | **SJF vs Priority** | Same workload | Both favour short or important jobs, but low-priority training may starve |
| C | **Fragmentation** | Small RAM (for example 16 GB), LLM and training jobs; run First Fit | A large LLM job waits although total free memory is enough; Best Fit or compaction fixes it |
| D | **Belady's anomaly** | Reference string `1,2,3,4,1,2,5,1,2,3,4,5`, FIFO with 3 frames then 4 frames | More frames gave more faults with FIFO; LRU does not have this problem |
| E | **Real priority** | Nice demo with nice 0, 5, 10 on one core | Real Linux gives the higher-priority process more CPU time, like our Priority scheduler |
| F | **Real load** | Start stress-ng, watch Live System tab | The simulator's model matches what the real machine shows |

## 9. Coding Conventions

- Python 3.10+, PEP 8, type hints on all public functions, one-line docstring minimum.
- Names: `snake_case` for functions and files, `PascalCase` for classes.
- Algorithm functions must **not modify** their input list (copy it first).
- No `print` in core modules; use return values.
- Tests live in `tests/` and are named `test_<module>.py`.
- Commit messages: `feat: add round robin`, `fix: rr queue order`, `docs: update readme`, `test: add sjf cases`.
