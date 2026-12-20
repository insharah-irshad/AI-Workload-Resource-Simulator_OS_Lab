# Insharah Irshad: Tech Lead

**Pillar:** Memory management + API shell and integration + README

You own the **connecting layer** and the **memory subsystem**. Ashweena's CPU scheduler and Aiman's workloads and metrics plug into the structure that you define.

## 1. Your Deliverables

| Area | File | Notes |
|---|---|---|
| Shared contract | `core/models.py` | `Process` dataclass and `Segment` type. **Freeze on Day 1.** |
| Memory | `core/memory_manager.py` | First, Best, Worst Fit, fragmentation, compaction, paging |
| Engine | `core/engine.py` | Memory-aware simulation that chains everyone's modules |
| Real demo | `core/cgroup_demo.py` | Real memory limit on Ubuntu |
| API shell | `api/main.py`, `api/schemas.py` | App, routers, `/health`, `/simulate/run`, `/compare` |
| Memory API | `api/routes_memory.py` | memory, compact, paging, cgroup endpoints |
| GUI | `frontend/app.py`, `api_client.py`, `colors.py`, `tabs/memory_tab.py`, `tabs/compare_tab.py` | Layout and two tabs |
| Tests | `tests/test_memory.py`, `tests/test_api.py` | |
| Docs | `README.md`, architecture diagram | |
| Lead duties | Repo, branches, pull request reviews, merging | |

## 2. Day 1: Your Setup Tasks (blocks the others)

- [ ] Create the repo, invite both teammates, set `main` as the default branch.
- [ ] Create the folder structure from `architecture.md`.
- [ ] Write `models.py`:
  ```python
  from dataclasses import dataclass

  @dataclass
  class Process:
      pid: int
      name: str
      workload_type: str
      arrival: int
      burst: int
      memory_mb: int
      priority: int

  Segment = tuple[int, int, int]   # (pid, start, end)
  Timeline = list[Segment]
  ```
- [ ] Add stubs in every module (`raise NotImplementedError`) with the signatures from `architecture.md`, section 5.
- [ ] Write the first `schemas.py` with `ProcessModel`, `SimulationRequest`, and `SegmentModel`.
- [ ] `api/main.py` with `/api/health` and router includes.
- [ ] `requirements.txt`:
  ```
  fastapi
  uvicorn
  pydantic
  streamlit
  plotly
  pandas
  psutil
  requests
  pytest
  httpx
  ```
  (`httpx` is needed by FastAPI's `TestClient`.)
- [ ] Push, then check the lab machine: Python version, `pip`, `stress-ng`, `systemd-run`, `sudo`.

## 3. Memory Manager (`core/memory_manager.py`)

### 3.1 `allocate(processes, total_mb, strategy) -> dict`

- Keep a sorted list of free holes `(start, size)`, starting with `[(0, total_mb)]`.
- Take processes in arrival order. Find candidate holes with `size >= memory_mb`.
- `first_fit`: lowest address. `best_fit`: smallest candidate. `worst_fit`: largest candidate.
- Allocate at the hole start and shrink or remove the hole.
- If nothing fits, add the pid to `waiting_pids`. If `memory_mb > total_mb`, add it to `rejected`.
- Return the `MemoryResult` dict from `architecture.md`.
- Validate `strategy` (raise `ValueError` for unknown names).

### 3.2 `free_block(result, pid)`

Remove the block, add a hole, **merge adjacent holes** (coalescing). The engine uses this when jobs finish.

### 3.3 `compact(result)`

Move all blocks to the start in order, create a single hole at the end, and return the new result plus `moved_mb`.

### 3.4 `simulate_paging(reference_string, frames, algorithm)`

- `fifo`: queue of loaded pages.
- `lru`: track last-used time per page.
- `optimal`: look ahead in the reference string.
- Return faults, hits, fault rate, and the step list.
- Required test: reference string `1,2,3,4,1,2,5,1,2,3,4,5` with FIFO gives **9 faults with 3 frames and 10 faults with 4 frames** (Belady's anomaly). Optimal with 3 frames gives 7 faults.

### 3.5 Tests (`tests/test_memory.py`)

- Best Fit picks the smallest hole; Worst Fit picks the largest; First Fit picks the lowest address.
- A job larger than total RAM is rejected.
- Fragmentation is 0 with one hole and above 0 with split holes.
- Coalescing merges adjacent free blocks.
- Compaction leaves exactly one hole.
- The three paging results above.

## 4. Engine (`core/engine.py`)

`run_simulation(processes, total_mb, fit, algorithm, quantum, preemptive=False)`:

1. Allocate memory; split into admitted and waiting jobs.
2. Schedule the admitted jobs with `run_scheduler(algorithm, jobs, quantum, preemptive)` (Ashweena's single entry point).
3. For each job that finishes in the timeline, free its memory and try to admit waiting jobs. Their effective arrival is the time of release.
4. Repeat until nothing is waiting. Anything that can never fit goes to `rejected`.
5. Call `compute_metrics` (Aiman) on the combined timeline.
6. Return `processes`, `memory`, `timeline`, `metrics`, `waiting_for_memory`, `rejected`.

Start with a simple round-based version, then improve. Do not wait for teammates: use small fake schedulers in your own tests until theirs are ready.

## 5. API Work

### `api/schemas.py`
Pydantic models for `Process`, `Segment`, `SimulationRequest`, `CompareRequest`, `MemoryRequest`, `PagingRequest`. Use `Field(ge=..., le=...)` limits so bad input returns clear 422 errors. Reuse them in the other routers.

### `api/main.py`
- Create the `FastAPI` app with title and description (shows in `/docs`).
- `app.include_router(...)` for the three routers.
- `GET /api/health`.
- `POST /api/simulate/run`: generate workload (Aiman), run engine, return the combined result.
- `POST /api/compare`: loop over the algorithms and fits on the **same generated workload**, collect only summary metrics.

### `api/routes_memory.py`
`/api/simulate/memory`, `/api/simulate/compact`, `/api/simulate/paging`, `/api/demo/cgroup`.

### `tests/test_api.py`
`TestClient` tests for `/health`, `/run`, `/compare` with a fixed seed.

## 6. Real Demo: cgroup Memory Limit (`core/cgroup_demo.py`)

Goal: show a real process killed or limited when it goes above a memory limit.

- A tiny Python script `memhog.py` allocates memory in 50 MB steps and prints progress.
- Run it with a limit:
  ```bash
  systemd-run --user --scope -p MemoryMax=300M python3 memhog.py
  # if the user scope does not work, try:
  sudo systemd-run --scope -p MemoryMax=300M python3 memhog.py
  ```
- Capture the output and the exit status; the process is killed by the OOM handler when it passes the limit.
- If neither works (no permission, or cgroups not delegated), return `{"available": false, "reason": "..."}` and use the fallback `resource.setrlimit(resource.RLIMIT_AS, ...)` in the child process.
- **Test this on the lab machine on Day 1.** If it fails, keep it as a bonus only.
- Do not use huge limits: stay below 500 MB so the lab machine stays safe.

## 7. GUI Work

- `frontend/app.py`: page config, sidebar form (see `design.md`, section 2), `st.tabs([...])`, session state, backend-offline banner.
- `frontend/api_client.py`: one function per endpoint, with a `BASE_URL` constant and basic error handling (`raise_for_status`, friendly messages).
- `frontend/colors.py`: workload colour map.
- `frontend/tabs/memory_tab.py`: memory bar (Plotly horizontal stacked bar), cards, waiting list, compaction button, paging expander, cgroup expander.
- `frontend/tabs/compare_tab.py`: grouped bar charts and the summary sentence.

## 8. README (`README.md`)

Sections: project title and one-line description, screenshots, features, architecture diagram, tech stack, installation, run commands, API overview (link to `/docs`), demo scenarios and seeds, folder structure, team and roles, limitations, future work.

Make the README strong. It is the first thing the instructor sees on GitHub.

## 9. Lead Duties

- Review every pull request within a few hours; a short comment is enough.
- Keep a short list of open bugs (GitHub Issues).
- Protect the contract: no changes to `models.py` or `schemas.py` without telling everyone.
- Keep the daily 10-minute check-in.
- Make sure **no one is stuck** (see Ashweena's and Aiman's files for their tasks).
- Prepare the final merge and the `v0.1` tag.

## 10. Daily Plan

| Day | Tasks |
|---|---|
| 1 | Repo, skeleton, contract, stubs, lab machine check, push |
| 2 | `allocate`, three fit strategies, fragmentation, tests |
| 3 | `free_block`, `compact`, `simulate_paging`, tests; memory router; review PRs |
| 4 | Dashboard shell and memory tab; engine; `/run`, `/compare`; compare tab |
| 5 | cgroup demo, engine polish, full integration test on the lab machine, README |
| 6 | Slides for your parts, rehearsal, final merge and tag |

## 11. Your Presentation Parts (about 4.5 minutes)

1. Problem, goals, and architecture overview (1.5 min).
2. Memory management: fit strategies, fragmentation, paging, Belady's anomaly (3 min).
3. You drive the live demo and the API `/docs` page.

## 12. Viva Questions to Prepare

1. What is the difference between First, Best, and Worst Fit? Which gives the least fragmentation here and why?
2. What is internal vs external fragmentation? Which one does your simulator measure?
3. What is compaction, and why can real OSes not always do it?
4. What is a page fault? Explain FIFO, LRU, and Optimal. Why is Optimal not usable in a real OS?
5. What is Belady's anomaly?
6. How does memory availability affect CPU scheduling in your engine?
7. Why is the API separate from the GUI?
8. What does a cgroup do? How is it different from `ulimit`?
9. Why do AI workloads (LLM serving, training) stress memory more than normal programs?
10. How did you split work and make sure the modules fit together?

## 13. Definition of Done

- [ ] Contract frozen and documented.
- [ ] All memory functions pass tests, including the Belady example.
- [ ] `/run` and `/compare` work with the other modules.
- [ ] Memory and Compare tabs work.
- [ ] README complete with screenshots.
- [ ] Clean clone runs on the lab machine.
- [ ] All pull requests reviewed and merged.
