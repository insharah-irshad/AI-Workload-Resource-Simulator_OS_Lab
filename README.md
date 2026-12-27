# AI Workload Resource Simulator

Operating Systems Lab project, BS Artificial Intelligence (Semester 5), Hamdard University, Karachi.

A simulator with a web dashboard that shows how an operating system's **CPU scheduling** and **memory allocation** decisions affect **AI workloads**: model training, real-time inference, LLM serving, data preprocessing, and batch prediction.

<!-- Add screenshots here, for example:
![CPU timeline](docs/screenshots/cpu.png)
![Memory map](docs/screenshots/memory.png)
![Comparison](docs/screenshots/compare.png)
-->

## Why this project

AI jobs behave very differently from normal programs. A training job needs minutes of CPU and many gigabytes of RAM, while an inference request needs milliseconds but must answer immediately. When they share one machine, the OS decides who runs first and who gets memory. Bad decisions cause long waits and memory that is free but unusable (fragmentation). This simulator makes those effects visible.

## Features

- **Workload generator:** five AI job types with realistic CPU, memory, and priority profiles; reproducible with a random seed.
- **CPU scheduling:** FCFS, SJF (non-preemptive and preemptive/SRTF), Priority (non-preemptive and preemptive), Round Robin with a configurable time quantum.
- **Memory management:** First Fit, Best Fit, Worst Fit, external fragmentation, merging of free holes, memory compaction.
- **Paging:** FIFO, LRU, and Optimal page replacement with page faults, hits, fault rate, and step-by-step frames (shows Belady's anomaly).
- **Memory-aware engine:** a job runs only after memory is allocated for it; waiting jobs are admitted when memory is released.
- **Metrics:** average waiting, turnaround, and response time, CPU utilization, throughput, context switches, per-job results.
- **Comparison:** 4 CPU algorithms x 3 memory strategies (12 combinations) on the **same** generated workload.
- **Live system monitor:** real CPU, per-core, RAM, swap, and load average of the Ubuntu machine (psutil).
- **Real Ubuntu demos (optional):** stress-ng load generation, `nice` priorities, and a cgroup memory limit.
- **REST API** with automatic interactive documentation, and a **Streamlit dashboard** with five tabs.

## Architecture

```
Streamlit dashboard (frontend/)
        |  HTTP + JSON (only through api_client.py)
FastAPI backend (api/)
        |
Core simulation modules (core/)
workloads | scheduler | memory_manager | metrics | engine | system_monitor
```

The dashboard never imports simulation code; it only calls the REST API. The core modules are plain Python functions that share one data contract (`core/models.py`).

## Tech stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ |
| Backend | FastAPI, Uvicorn, Pydantic |
| Dashboard | Streamlit, Plotly, Pandas |
| System stats | psutil |
| Real load (optional) | stress-ng |
| Tests | pytest |
| Platform | Ubuntu |

## Installation (Ubuntu)

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv git stress-ng -y

git clone https://github.com/insharah-irshad/AI-Workload-Resource-Simulator_OS_Lab.git
cd AI-Workload-Resource-Simulator_OS_Lab

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

`stress-ng` is only needed for the optional stress-test demo.

## Running

Use two terminals, both inside the project folder with the virtual environment active.

```bash
# Terminal 1: backend (API docs at http://127.0.0.1:8000/docs)
uvicorn api.main:app --reload

# Terminal 2: dashboard (opens at http://localhost:8501)
streamlit run frontend/app.py
```

## Using the dashboard

1. Choose the workload (number of jobs, job mix, seed), the CPU algorithm, and the memory settings in the sidebar.
2. Press **Run simulation**.
3. Explore the tabs:
   - **CPU Timeline:** Gantt chart coloured by workload type, plus the job table.
   - **Memory:** RAM map, fragmentation numbers, waiting jobs, and buttons to free finished jobs, retry waiting jobs, and compact memory. The paging simulator is inside this tab.
   - **Metrics:** performance cards, waiting time per workload type, per-job results.
   - **Compare:** all 12 algorithm combinations on the same workload.
   - **Live System:** real CPU and RAM of this machine, with an optional, guarded stress test.

## Demo scenarios

| Scenario | What to do | What it shows |
|---|---|---|
| Convoy effect | Run FCFS, then Round Robin with the same seed | Short inference jobs wait behind long training jobs under FCFS |
| Algorithm comparison | Open **Compare** and press the button | Which CPU algorithm and memory strategy suits the mixed AI workload |
| Fragmentation | In **Memory**, free a few small finished jobs, press **Retry waiting jobs**, then **Compact memory**, then retry again | Memory can be free in total but unusable until it is compacted |
| Belady's anomaly | Paging simulator, reference string `1,2,3,4,1,2,5,1,2,3,4,5`, FIFO with 3 frames, then 4 frames | FIFO gives 9 faults with 3 frames and 10 with 4 frames; LRU does not |

## Workload profiles

Lower priority number means higher priority.

| Type | CPU burst | Memory | Priority |
|---|---|---|---|
| training | 40 to 80 | 4096 to 8192 MB | 4 |
| inference | 2 to 8 | 512 to 1536 MB | 1 |
| preprocessing | 10 to 25 | 1024 to 2048 MB | 3 |
| llm | 25 to 50 | 6144 to 10240 MB | 2 |
| batch | 10 to 20 | 256 to 1024 MB | 4 |

## Metrics

- Turnaround time = completion time - arrival time
- Waiting time = turnaround time - burst time
- Response time = first start time - arrival time
- Throughput = completed jobs / makespan
- External fragmentation = (1 - largest free hole / total free memory) x 100

## API overview

Interactive documentation: `http://127.0.0.1:8000/docs`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend check |
| POST | `/api/simulate/run` | Full simulation: workload, memory, CPU, metrics |
| POST | `/api/compare` | 4 CPU algorithms x 3 memory strategies on one workload |
| POST | `/api/simulate/cpu` | One CPU scheduling algorithm |
| POST | `/api/simulate/memory` | Memory allocation |
| POST | `/api/simulate/free` | Free finished jobs and merge holes |
| POST | `/api/simulate/admit` | Retry loading waiting jobs |
| POST | `/api/simulate/compact` | Memory compaction |
| POST | `/api/simulate/paging` | Page replacement |
| POST | `/api/workloads/generate` | Generate AI jobs |
| POST | `/api/metrics` | Metrics from jobs and a timeline |
| GET | `/api/system/live` | Real CPU and RAM stats |
| POST | `/api/system/stress` | Start a limited stress-ng load |
| POST | `/api/system/stress/stop` | Stop the stress test |
| POST | `/api/demo/nice` | Real `nice` priority demo |
| POST | `/api/demo/cgroup` | Real memory-limit demo |

## Project structure

```
api/        FastAPI app, schemas, and routers (cpu, memory, metrics)
core/       models, workloads, scheduler, memory_manager, metrics, engine,
            system_monitor, nice_demo, cgroup_demo
frontend/   Streamlit app, api_client.py, colors.py, tabs/
tests/      pytest suite for every module and endpoint
```

## Tests

```bash
pytest -q
```

## Team

| Member | Responsibility |
|---|---|
| Insharah Irshad (tech lead) | Memory management, paging, memory-aware engine, API integration (`/run`, `/compare`), dashboard, cgroup demo, README |
| Ashweena Khurram | CPU scheduling algorithms, `nice` demo, CPU API |
| Syeda Aiman Sarfaraz | Workload generator, metrics, live system monitor, stress-ng integration, report |

## Limitations

- This is a simulation. Jobs are modelled as processes with CPU and memory needs; no real AI models run.
- The memory-aware engine admits waiting jobs in batches: memory is released after a whole batch finishes, not at the moment each single job completes.
- The real-system demos depend on Ubuntu permissions and on available RAM. The stress test is capped to protect the machine.
