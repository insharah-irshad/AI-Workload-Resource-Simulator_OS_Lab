"""Metrics tab: performance numbers of the last simulation."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend.colors import FALLBACK_COLOR, WORKLOAD_COLORS


def render() -> None:
    run = st.session_state.get("run")
    st.subheader("Performance metrics")
    if run is None:
        st.info("Run a simulation first.")
        return

    m = run["result"]["metrics"]
    top = st.columns(4)
    top[0].metric("Average waiting time", f"{m['avg_waiting']:.2f}")
    top[1].metric("Average turnaround time", f"{m['avg_turnaround']:.2f}")
    top[2].metric("Average response time", f"{m['avg_response']:.2f}")
    top[3].metric("CPU utilization", f"{m['cpu_utilization_pct']:.1f}%")
    bottom = st.columns(3)
    bottom[0].metric("Throughput (jobs per time unit)", f"{m['throughput']:.4f}")
    bottom[1].metric("Makespan", m["makespan"])
    bottom[2].metric("Context switches", m["context_switches"])

    procs = pd.DataFrame(run["processes"])[["pid", "name", "workload_type"]]
    per = pd.DataFrame(m["per_process"]).merge(procs, on="pid")

    st.markdown("**Average waiting time per workload type** (who suffers most?)")
    avg = per.groupby("workload_type")["waiting"].mean().round(2)
    fig = go.Figure(go.Bar(
        x=list(avg.index), y=list(avg.values),
        marker_color=[WORKLOAD_COLORS.get(t, FALLBACK_COLOR) for t in avg.index],
        text=[f"{v:.1f}" for v in avg.values], textposition="outside"))
    fig.update_layout(height=320, yaxis_title="Waiting time", margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, key="wait_by_type", width="stretch")

    st.markdown("**Per-job results**")
    table = per[["pid", "name", "workload_type", "completion", "turnaround", "waiting", "response"]]
    table = table.rename(columns={
        "pid": "PID", "name": "Job", "workload_type": "Type", "completion": "Completion",
        "turnaround": "Turnaround", "waiting": "Waiting", "response": "Response"})
    st.dataframe(table, hide_index=True, width="stretch")
