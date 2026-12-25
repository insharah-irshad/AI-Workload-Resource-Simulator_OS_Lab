"""Metrics tab. Owner: Aiman."""
import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.colors import WORKLOAD_COLORS



def render(result: dict | None) -> None:
    if not result:
        st.info("Choose settings in the sidebar and press Run")
        return
    m = result["metrics"]
    cards = st.columns(4)
    cards[0].metric("Average waiting", m["avg_waiting"])
    cards[1].metric("Average turnaround", m["avg_turnaround"])
    cards[2].metric("CPU utilization", f'{m["cpu_utilization_pct"]}%')
    cards[3].metric("Throughput", m["throughput"])

    if m["per_process"]:
        jobs = pd.DataFrame(result["processes"])[["pid", "name", "workload_type"]]
        table = jobs.merge(pd.DataFrame(m["per_process"]), on="pid")
        st.dataframe(table, hide_index=True)
        by_type = table.groupby("workload_type", as_index=False)["waiting"].mean()
        st.plotly_chart(px.bar(by_type, x="workload_type", y="waiting",
                               color="workload_type", color_discrete_map=WORKLOAD_COLORS,
                               title="Average waiting time per workload type"))

    if result.get("waiting_for_memory"):
        st.caption(f'Waited for memory (pid): {result["waiting_for_memory"]}')
    if result.get("rejected"):
        st.caption(f'Rejected (pid): {result["rejected"]}')
