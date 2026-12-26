"""Compare tab: 4 CPU algorithms x 3 memory strategies on the same workload."""
import pandas as pd
import plotly.express as px
import streamlit as st

from frontend import api_client

ALGO_NAMES = {"fcfs": "FCFS", "sjf": "SJF", "priority": "Priority", "round_robin": "Round Robin"}
FIT_NAMES = {"first_fit": "First Fit", "best_fit": "Best Fit", "worst_fit": "Worst Fit"}
METRICS = {
    "avg_waiting": "Average waiting time",
    "avg_turnaround": "Average turnaround time",
    "avg_response": "Average response time",
    "cpu_utilization_pct": "CPU utilization (%)",
    "throughput": "Throughput",
    "context_switches": "Context switches",
}


def _table(data: dict) -> pd.DataFrame:
    rows = []
    for r in data["results"]:
        m = r["metrics"]
        rows.append({
            "Algorithm": ALGO_NAMES.get(r["algorithm"], r["algorithm"]),
            "Memory strategy": FIT_NAMES.get(r["memory_strategy"], r["memory_strategy"]),
            "avg_waiting": m["avg_waiting"], "avg_turnaround": m["avg_turnaround"],
            "avg_response": m["avg_response"], "cpu_utilization_pct": m["cpu_utilization_pct"],
            "throughput": m["throughput"], "context_switches": m["context_switches"],
            "Waited for memory": len(r.get("waiting_for_memory", [])),
            "Rejected": len(r.get("rejected", [])),
        })
    return pd.DataFrame(rows)


def _memory_snapshots(data: dict) -> pd.DataFrame:
    rows = []
    for fit in data["memory_strategies"]:
        mem = api_client.simulate_memory(data["processes"], data["total_ram_mb"], fit)
        rows.append({
            "Memory strategy": FIT_NAMES.get(fit, fit),
            "Jobs loaded at start": len(mem["blocks"]),
            "Jobs waiting": len(mem["waiting_pids"]),
            "Jobs rejected": len(mem["rejected"]),
            "Utilization (%)": mem["utilization_pct"],
            "External fragmentation (%)": mem["external_fragmentation_pct"],
        })
    return pd.DataFrame(rows)


def render(cfg: dict) -> None:
    st.subheader("Compare all algorithms")
    st.caption("The same generated workload is used for all 12 combinations, "
               "so every difference comes from the algorithms.")

    if st.button("Compare all 12 combinations"):
        if sum(cfg["mix"].values()) == 0:
            st.error("Give at least one job type a weight above 0.")
        else:
            try:
                with st.spinner("Running 12 simulations..."):
                    payload = {k: cfg[k] for k in
                               ("num_jobs", "mix", "seed", "total_ram_mb", "quantum", "preemptive")}
                    data = api_client.compare(payload)
                    st.session_state["compare"] = data
                    st.session_state["compare_mem"] = _memory_snapshots(data)
            except api_client.ApiError as e:
                st.error(str(e))

    data = st.session_state.get("compare")
    if data is None:
        st.info("Press the button to run the comparison with the settings in the sidebar.")
        return

    st.write(f"{data['num_jobs']} jobs, seed {data['seed']}, "
             f"{data['total_ram_mb'] // 1024} GB RAM, {data['total_combinations']} combinations.")
    df = _table(data)

    best = df.loc[df["avg_waiting"].idxmin()]
    fast = df.loc[df["avg_response"].idxmin()]
    c = st.columns(2)
    c[0].success(f"Lowest average waiting time: {best['Algorithm']} + {best['Memory strategy']} "
                 f"({best['avg_waiting']:.2f})")
    c[1].success(f"Fastest average response: {fast['Algorithm']} + {fast['Memory strategy']} "
                 f"({fast['avg_response']:.2f})")

    metric = st.selectbox("Metric to chart", list(METRICS), format_func=METRICS.get)
    fig = px.bar(df, x="Algorithm", y=metric, color="Memory strategy", barmode="group",
                 labels={metric: METRICS[metric]})
    fig.update_layout(height=380, margin=dict(l=0, r=0, t=20, b=0))
    st.plotly_chart(fig, key="compare_chart", width="stretch")

    st.markdown("**All 12 combinations**")
    st.dataframe(df.rename(columns=METRICS), hide_index=True, width="stretch")

    mem_df = st.session_state.get("compare_mem")
    if mem_df is not None:
        st.markdown("**Memory strategies on the same jobs** (snapshot when all jobs arrive)")
        st.dataframe(mem_df, hide_index=True, width="stretch")
