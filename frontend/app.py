"""Dashboard shell: sidebar and tabs. Talks to the backend only through api_client."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from frontend import api_client
from frontend.tabs import compare_tab, cpu_tab, live_tab, memory_tab, metrics_tab

ALGORITHMS = {"fcfs": "FCFS", "sjf": "SJF", "priority": "Priority", "round_robin": "Round Robin"}
FITS = {"first_fit": "First Fit", "best_fit": "Best Fit", "worst_fit": "Worst Fit"}
JOB_TYPES = ["training", "inference", "preprocessing", "llm", "batch"]
DEFAULT_MIX = {"training": 1, "inference": 4, "preprocessing": 2, "llm": 1, "batch": 2}

st.set_page_config(page_title="AI Workload Resource Simulator", layout="wide")
st.title("AI Workload Resource Simulator")
st.caption("How CPU scheduling and memory allocation affect AI workloads")

try:
    api_client.health()
except api_client.ApiError as e:
    st.error(str(e))
    st.stop()


def sidebar() -> tuple[dict, bool]:
    with st.sidebar:
        st.header("Workload")
        num_jobs = st.slider("Number of jobs", 3, 50, 10)
        st.caption("Job mix (relative weights)")
        mix = {}
        cols = st.columns(2)
        for i, t in enumerate(JOB_TYPES):
            mix[t] = cols[i % 2].number_input(t.capitalize(), 0, 10, DEFAULT_MIX[t], key=f"mix_{t}")
        seed = st.number_input("Random seed", 0, 99999, 42)

        st.header("CPU")
        algorithm = st.selectbox("Algorithm", list(ALGORITHMS), index=3,
                                 format_func=ALGORITHMS.get)
        quantum = st.slider("Time quantum (Round Robin)", 1, 20, 4,
                            disabled=algorithm != "round_robin")
        preemptive = st.checkbox("Preemptive (SJF and Priority)",
                                 disabled=algorithm not in ("sjf", "priority"))

        st.header("Memory")
        ram_gb = st.slider("Total RAM (GB)", 4, 64, 16)
        fit = st.selectbox("Fit strategy", list(FITS), index=1, format_func=FITS.get)

        run = st.button("▶ Run simulation", type="primary")

    cfg = {
        "num_jobs": num_jobs,
        "mix": {k: int(v) for k, v in mix.items()},
        "seed": int(seed),
        "total_ram_mb": ram_gb * 1024,
        "fit": fit,
        "algorithm": algorithm,
        "quantum": quantum,
        "preemptive": bool(preemptive) and algorithm in ("sjf", "priority"),
    }
    return cfg, run


cfg, run = sidebar()

if run:
    if sum(cfg["mix"].values()) == 0:
        st.error("Give at least one job type a weight above 0.")
    else:
        try:
            with st.spinner("Simulating..."):
                result = api_client.run_simulation(cfg)
                snapshot = api_client.simulate_memory(
                    result["processes"], cfg["total_ram_mb"], cfg["fit"])
            st.session_state["run"] = result
            st.session_state["mem_snapshot"] = snapshot
            st.session_state["mem_before_compact"] = None
            st.session_state.pop("mem_message", None)
        except api_client.ApiError as e:
            st.error(str(e))

t_cpu, t_mem, t_metrics, t_compare, t_live = st.tabs(
    ["CPU Timeline", "Memory", "Metrics", "Compare", "Live System"])
with t_cpu:
    cpu_tab.render()
with t_mem:
    memory_tab.render()
with t_metrics:
    metrics_tab.render()
with t_compare:
    compare_tab.render(cfg)
with t_live:
    live_tab.render()
