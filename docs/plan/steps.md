# Steps: AI Workload Resource Simulator

Step-by-step plan for **all three members**. The plan uses relative days (Day 1 to Day 6). Replace them with real dates once the submission and presentation date from the instructor is known.

| Member | Pillar | Detailed file |
|---|---|---|
| Insharah Irshad | Memory management, API shell, integration, README | `insharah.md` |
| Ashweena Khurram | CPU scheduling, real priority demo, algorithm notes | `ashweena.md` |
| Syeda Aiman Sarfaraz | Workloads, metrics, live system, report | `aiman.md` |

---

## Phase 0: Setup (Day 1, everyone)

### Insharah
- [ ] Create the GitHub repo `ai-workload-simulator` (private or public as the group prefers) and invite Ashweena and Aiman as collaborators.
- [ ] Create the folder structure from `architecture.md`.
- [ ] Write `core/models.py` (`Process`), `api/schemas.py` (first version), and an `api/main.py` with the `/api/health` endpoint.
- [ ] Add function **stubs** with docstrings and `raise NotImplementedError` in every module so each person sees exactly what to implement.
- [ ] Write `requirements.txt` and `.gitignore` (ignore `venv/`, `__pycache__/`, `.pytest_cache/`).
- [ ] Push to `main` and tell the others to clone.
- [ ] On the **lab machine**, check: `python3 --version`, `pip`, `stress-ng`, `systemd-run`, and whether `sudo` works. Share the results with the group.

### Ashweena and Aiman
- [ ] Accept the invitation and clone the repo.
- [ ] Create a virtual environment and install requirements:
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt
  ```
- [ ] Run `uvicorn api.main:app --reload` and open `http://127.0.0.1:8000/docs` to confirm the setup works.
- [ ] Create your own branch (`feature/cpu-ashweena` or `feature/workloads-aiman`).
- [ ] Read `architecture.md` sections 4 and 5, and your own task file.

**Checkpoint M0:** all three can run the health endpoint and see the stubs.

---

## Phase 1: Core modules (Day 1 to Day 3)

| Insharah | Ashweena | Aiman |
|---|---|---|
| `memory_manager.py`: `allocate` with First, Best, Worst Fit | `scheduler.py`: `fcfs`, then `sjf` | `workloads.py`: profiles table and `generate_workload` |
| Free block merging and fragmentation numbers | `priority_scheduling` | `metrics.py`: turnaround, waiting, response |
| `compact` | `round_robin` | CPU utilization, throughput, context switches |
| `simulate_paging`: FIFO, LRU, Optimal | Preemptive versions of SJF and Priority | `system_monitor.get_live_stats()` |
| Unit tests in `tests/test_memory.py` | Unit tests in `tests/test_scheduler.py` | Unit tests in `tests/test_workloads.py`, `tests/test_metrics.py` |

Rules for this phase:
- Work only in your own files.
- Commit at least once a day with a clear message.
- Test with a small hand-calculated example before writing more code.
- If you need a change in `models.py` or `schemas.py`, ask Insharah instead of editing it yourself.

**Checkpoint M1 (end of Day 3):** every core function returns correct results on its tests. Open a pull request into `main`.

---

## Phase 2: API routers (Day 2 to Day 4)

| Insharah | Ashweena | Aiman |
|---|---|---|
| `api/schemas.py` final version | `api/routes_cpu.py`: `/api/simulate/cpu` | `api/routes_metrics.py`: `/api/workloads/generate`, `/api/metrics` |
| `api/routes_memory.py`: `/simulate/memory`, `/compact`, `/paging` | `/api/demo/nice` | `/api/system/live`, `/api/system/stress`, `/api/system/stress/stop` |
| `api/main.py`: includes all routers, `/health` | Tests with `TestClient` | Tests with `TestClient` |

Each router can be tested in the `/docs` page before the GUI exists.

**Checkpoint:** every endpoint of your owner list works from `/docs` with example data.

---

## Phase 3: Dashboard tabs (Day 3 to Day 4)

| Insharah | Ashweena | Aiman |
|---|---|---|
| `frontend/app.py`: layout, sidebar, session state | `frontend/tabs/cpu_tab.py`: Gantt chart, job table, nice demo | `frontend/tabs/metrics_tab.py`: cards, table, chart |
| `frontend/api_client.py` | | `frontend/tabs/live_tab.py`: gauges, stress panel |
| `frontend/tabs/memory_tab.py`: memory bar, compaction, paging | | |
| `frontend/colors.py` | | |

Each tab file exposes one function, `render(result)` (or `render()` for the live tab), so `app.py` only calls them.

**Checkpoint M2 (Day 4):** all tabs render with real API data.

---

## Phase 4: Integration (Day 4 to Day 5, led by Insharah)

- [ ] **Insharah:** write `core/engine.py` (memory-aware simulation).
- [ ] **Insharah:** implement `POST /api/simulate/run` and `POST /api/compare`.
- [ ] **Insharah:** `frontend/tabs/compare_tab.py`.
- [ ] **Everyone:** run the full flow from the sidebar to every tab; write down bugs in a shared list (GitHub Issues or a chat note).
- [ ] **Owners fix** bugs in their own modules the same day.
- [ ] Merge all branches into `main`; tag `v0.1`.

**Checkpoint M3:** one click on Run fills all tabs.

---

## Phase 5: Bonus and polish (Day 5)

| Insharah | Ashweena | Aiman |
|---|---|---|
| `core/cgroup_demo.py` and endpoint | `core/nice_demo.py` polishing and chart | stress-ng safety limits tested |
| Memory-aware engine improvements | Compare numbers with hand calculations | Auto-refresh in Live tab |
| Final UI polish across tabs | Starvation and aging note | Rolling CPU chart |

Also (everyone):
- [ ] Run the project on the **lab Ubuntu machine** from a clean clone.
- [ ] Fix any path, permission, or version problem.
- [ ] Choose and fix the **demo seeds** for scenarios A to F in `design.md`.
- [ ] Record a short **backup screen recording** of the full demo.

**Checkpoint M4:** a clean clone works on the lab machine following only the README.

---

## Phase 6: Documents and presentation (Day 5 to Day 6)

| Insharah | Ashweena | Aiman |
|---|---|---|
| `README.md` (install, run, features, screenshots, team) | `docs/scheduling_notes.md` | `docs/report.md` (full project report) |
| Architecture slide and diagram | CPU scheduling slides | Workloads, metrics, results slides |
| Memory management slides | Conclusion slide | Slide deck assembly and formatting |

- [ ] Add screenshots of every tab to the README and report.
- [ ] Rehearse the presentation twice with a timer.
- [ ] Every member prepares answers to the **viva questions** in their own task file.

---

## Presentation plan (about 12 minutes)

| Part | Who | Time |
|---|---|---|
| Problem and goals, architecture overview | Insharah | 1.5 min |
| AI workload types and metrics | Aiman | 2.5 min |
| CPU scheduling and Gantt results | Ashweena | 3 min |
| Memory management, fragmentation, paging | Insharah | 3 min |
| Live demo (Insharah drives, others narrate their tab) | All | 2 min |
| Comparison results and conclusion | Aiman and Ashweena | 1 min |

Questions: whoever owns the module answers; others add if needed.

---

## Git workflow

```bash
git checkout main && git pull                  # start every day with this
git checkout feature/<your-branch>
git merge main                                 # bring in latest changes
# work, then:
git add <your files>
git commit -m "feat: round robin scheduler"
git push origin feature/<your-branch>
```

1. Open a **pull request** into `main` when a module passes its tests.
2. Insharah reviews (one clear comment is enough) and merges.
3. Never push directly to `main` after Day 1.
4. Never edit someone else's file without telling them. Ask them or open an issue.

---

## Daily routine

- 10-minute check-in: what is done, what is next, what blocks you.
- Before ending the day: push your branch.
- If stuck for more than 30 minutes, ask in the group chat.

---

## Definition of Done (per module)

- [ ] Works on the inputs in the contract.
- [ ] Does not change the input list.
- [ ] Has type hints and docstrings.
- [ ] Has tests, and `pytest -q` passes.
- [ ] Endpoint works from `/docs`.
- [ ] GUI tab shows the result.
- [ ] Owner can explain the code line by line.
- [ ] Pull request merged.

---

## Final submission checklist

- [ ] `main` branch runs from a clean clone on the lab machine.
- [ ] `requirements.txt` is complete.
- [ ] README has install and run instructions and screenshots.
- [ ] Report and slides finished.
- [ ] Demo seeds noted, backup recording saved.
- [ ] Laptop or lab machine prepared for presentation: backend and frontend start in under a minute.
- [ ] stress-ng and any real demos tested **before** the class, never for the first time during it.
