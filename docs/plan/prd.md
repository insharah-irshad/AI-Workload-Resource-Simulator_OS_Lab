# PRD: AI Workload Resource Simulator

| | |
|---|---|
| **Course** | Operating Systems Lab, BS Artificial Intelligence, Semester 5, Hamdard University |
| **Team** | Insharah Irshad (Tech Lead), Ashweena Khurram, Syeda Aiman Sarfaraz |
| **Version** | 1.0 |
| **Date** | 21 December 2026 |
| **Platform** | Ubuntu Desktop |

---

## 1. Overview

The **AI Workload Resource Simulator** is a software tool that simulates different kinds of AI workloads (model training, real-time inference, LLM serving, data preprocessing, batch prediction) and shows how **CPU scheduling** and **memory allocation** decisions of an operating system affect performance and resource utilization.

The user configures a mix of AI jobs and OS policies, runs the simulation, and sees the results in a web dashboard: a Gantt chart of CPU usage, a memory map with fragmentation, performance metrics, and side-by-side algorithm comparisons. A **Live System** tab shows the real Ubuntu machine's CPU and RAM, so simulation and real OS behaviour can be compared.

## 2. Problem Statement

AI workloads are very different from normal programs. A training job needs a lot of CPU time and gigabytes of RAM for hours. An inference request needs only milliseconds, but must respond immediately. When both share one machine, the OS decides who runs first and who gets memory. Bad decisions cause long waiting times, wasted CPU, and memory that is free but unusable (fragmentation).

Textbook OS algorithms are usually taught with abstract examples (P1, P2, P3). Students rarely see how the algorithms behave on realistic, modern workloads. This project fills that gap.

## 3. Goals

1. Implement core OS algorithms (CPU scheduling and memory allocation) correctly.
2. Model realistic AI workloads with different CPU, memory, and priority profiles.
3. Present results visually and interactively so the effect of each policy is easy to understand.
4. Compare algorithms on the same workload and explain which one suits which workload.
5. Connect the simulation to the real Ubuntu system (live stats, real priority and memory-limit demos).
6. Deliver clean, modular, tested code that three people can build in parallel.

## 4. Non-Goals

- Running real AI models (jobs are simulated as processes with resource needs).
- Simulating a GPU or multi-node cluster.
- Writing a real kernel scheduler or memory manager.
- Multi-user accounts, authentication, or cloud deployment.

## 5. Target Audience

| Audience | Need |
|---|---|
| Course instructor | See correct algorithms, clear results, and that each member contributed equally |
| Classmates | Understand OS concepts through a visual demo |
| The team | A well-structured project to present and to show on GitHub and CVs |

## 6. Feature List

Priority: **M** = Must have, **S** = Should have, **C** = Could have (bonus).

| ID | Feature | Owner | Priority |
|---|---|---|---|
| F1 | AI workload generator with 5 job types | Aiman | M |
| F2 | CPU scheduling: FCFS, SJF, Priority, Round Robin | Ashweena | M |
| F3 | Memory allocation: First Fit, Best Fit, Worst Fit, fragmentation report | Insharah | M |
| F4 | Metrics engine: waiting, turnaround, response, utilization, throughput | Aiman | M |
| F5 | REST API (FastAPI) exposing every module | All (Insharah owns the app shell) | M |
| F6 | Streamlit dashboard with tabs | All (one or two tabs each) | M |
| F7 | Algorithm comparison (same workload, all algorithms) | Insharah | M |
| F8 | Preemptive SJF (SRTF) and preemptive Priority | Ashweena | S |
| F9 | Memory-aware simulation (job waits until memory is free) | Insharah | S |
| F10 | Live system monitor (psutil) | Aiman | S |
| F11 | stress-ng launcher with safety limits | Aiman | S |
| F12 | Memory compaction | Insharah | S |
| F13 | Paging and page replacement: FIFO, LRU, Optimal | Insharah | S |
| F14 | Real `nice` priority demo | Ashweena | C |
| F15 | Real cgroup memory-limit demo | Insharah | C |

## 7. Functional Requirements

**Workloads**
- FR-1: The system generates `n` jobs from a user-chosen mix of job types.
- FR-2: Each job has: pid, name, workload type, arrival time, burst time, memory (MB), priority.
- FR-3: Generation is reproducible when a random seed is given.

**CPU scheduling**
- FR-4: The user can select FCFS, SJF, Priority, or Round Robin.
- FR-5: Round Robin accepts a time quantum from the user.
- FR-6: The output is a timeline of `(pid, start, end)` segments that can be drawn as a Gantt chart.

**Memory**
- FR-7: The user can set total RAM and select First Fit, Best Fit, or Worst Fit.
- FR-8: The output is a memory map: allocated blocks, free holes, jobs that did not fit, and external fragmentation.
- FR-9: The user can run compaction and see the memory map before and after.
- FR-10: The user can run page replacement (FIFO, LRU, Optimal) on a reference string with a chosen number of frames and see the page fault count.

**Metrics and comparison**
- FR-11: The system computes average waiting, turnaround, and response time, CPU utilization, throughput, and context-switch count.
- FR-12: The comparison view runs all CPU algorithms (and all fit strategies) on the same workload and shows charts side by side.

**Live system**
- FR-13: The dashboard shows real CPU % (overall and per core), RAM %, swap, and load average, refreshed on demand or automatically.
- FR-14: The user can start and stop a stress-ng load with limits that protect the lab machine.

**Dashboard and API**
- FR-15: Every feature above is available through a JSON REST endpoint with automatic documentation at `/docs`.
- FR-16: The dashboard only talks to the backend through the REST API.

## 8. Workload Profiles

Lower priority number means higher priority (1 = highest). Burst is in abstract time units.

| Type | Burst | Memory | Priority | Meaning |
|---|---|---|---|---|
| `training` | 40 to 80 | 4096 to 8192 MB | 4 | Long, heavy, can wait |
| `inference` | 2 to 8 | 512 to 1536 MB | 1 | Short, must respond fast |
| `preprocessing` | 10 to 25 | 1024 to 2048 MB | 3 | Medium data cleaning job |
| `llm` | 25 to 50 | 6144 to 10240 MB | 2 | Long and memory hungry, user-facing |
| `batch` | 10 to 20 | 256 to 1024 MB | 4 | Small background prediction job |

Arrival times are random in a small window (for example 0 to 20) so that jobs overlap.

## 9. Non-Functional Requirements

| Area | Requirement |
|---|---|
| Correctness | Algorithm outputs match hand-calculated textbook examples (verified by unit tests) |
| Performance | A simulation of up to 50 jobs returns in under 2 seconds |
| Usability | A new user can run a full simulation in 3 clicks without reading instructions |
| Modularity | Each module is a pure Python function with documented inputs and outputs; no module imports another person's module internals |
| Reliability | Invalid input returns a clear error message, never a crash |
| Safety | stress-ng is capped (max 4 workers, max 50% of RAM, max 60 seconds) |
| Portability | Runs on Ubuntu Desktop with Python 3.10+ using `requirements.txt` |
| Maintainability | PEP 8 style, type hints, docstrings, `pytest` tests for every module |

## 10. Success Criteria

1. All **Must** features work end to end in the live demo.
2. FCFS vs Round Robin shows a visible, explainable difference on the same workload.
3. The memory tab shows fragmentation and a job that cannot load although total free memory is large enough.
4. Each member can explain their own code and answer questions.
5. GitHub history shows commits and pull requests from all three members.
6. At least 3 Should-have features are completed.

## 11. Constraints and Assumptions

- Team of three, with different experience levels; modules are scoped accordingly.
- The deadline is set by the instructor; the plan in `steps.md` uses relative days and must be adjusted to the real date.
- Lab machines run Ubuntu Desktop. We assume Python 3 and internet access for `pip` are available. If not, the same packages are installed from our own laptops.
- Real-system demos (cgroups, nice) may need permissions that lab accounts lack, so they are optional and have fallbacks.

## 12. Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Integration breaks because modules use different formats | High | Freeze the data contract (`models.py` and `schemas.py`) on Day 1 |
| One member falls behind | High | Daily 10-minute sync; Insharah reviews progress; tasks are small and independent |
| Lab machine blocks `sudo`, cgroups, or stress-ng | Medium | Test on the lab machine early; use `ulimit` or `resource` as fallback; keep these features optional |
| stress-ng freezes the machine | Medium | Hard limits in the API; never run unbounded |
| Merge conflicts | Medium | One owner per file, one branch per person, small pull requests |
| Demo fails live | High | Prepare a seeded scenario, test on the presentation machine, record a backup screen recording |
| Algorithm bugs | Medium | Unit tests with hand-calculated expected results |

## 13. Milestones

| Milestone | Target |
|---|---|
| M0: Repo and skeleton pushed, everyone can run the hello endpoint | Day 1 |
| M1: Core modules finished with tests | Day 3 |
| M2: All routers and GUI tabs working | Day 4 |
| M3: Integration (`/run`, `/compare`) and memory-aware engine done | Day 4 to 5 |
| M4: Bonus features, polish, bug fixing on the lab machine | Day 5 |
| M5: README, report, slides, and rehearsal complete | Day 6 |

## 14. Deliverables

1. Source code on GitHub (all three contributors).
2. Working dashboard and API.
3. `README.md` (Insharah).
4. Project report (Aiman).
5. Algorithm notes (Ashweena).
6. Presentation slides and a live demo.
7. Documentation set: `prd.md`, `architecture.md`, `design.md`, `steps.md`, and one task file per member.
