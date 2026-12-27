"""CPU tab: Gantt chart of the CPU timeline and the job table."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend.colors import FALLBACK_COLOR, WORKLOAD_COLORS

ALGO_NAMES = {"fcfs": "FCFS", "sjf": "SJF", "priority": "Priority", "round_robin": "Round Robin"}


def segments(timeline: list) -> list[tuple[int, int, int]]:
    """Accept [pid, start, end] lists or {"pid", "start", "end"} dicts."""
    out = []
    for s in timeline:
        if isinstance(s, dict):
            out.append((s["pid"], s["start"], s["end"]))
        else:
            out.append((s[0], s[1], s[2]))
    return out


def gantt(processes: list[dict], timeline: list) -> go.Figure:
    by_pid = {p["pid"]: p for p in processes}
    names = [p["name"] for p in sorted(processes, key=lambda p: p["pid"])]
    groups: dict[str, dict] = {}
    for pid, start, end in segments(timeline):
        p = by_pid.get(pid)
        if p is None:
            continue
        g = groups.setdefault(p["workload_type"], {"x": [], "base": [], "y": [], "hover": []})
        g["x"].append(end - start)
        g["base"].append(start)
        g["y"].append(p["name"])
        g["hover"].append(f"{p['name']}<br>time {start} to {end} (length {end - start})")

    fig = go.Figure()
    for wtype, g in groups.items():
        fig.add_trace(go.Bar(
            x=g["x"], base=g["base"], y=g["y"], orientation="h", name=wtype,
            marker=dict(color=WORKLOAD_COLORS.get(wtype, FALLBACK_COLOR),
                        line=dict(color="white", width=1)),
            hovertext=g["hover"], hoverinfo="text",
        ))
    fig.update_layout(
        barmode="overlay", height=max(320, 34 * len(names) + 140),
        xaxis_title="Time units", legend_title="Workload type",
        yaxis=dict(categoryorder="array", categoryarray=names, autorange="reversed"),
        margin=dict(l=0, r=0, t=20, b=0),
    )
    return fig


def render() -> None:
    run = st.session_state.get("run")
    st.subheader("CPU timeline")
    if run is None:
        st.info("Set the workload in the sidebar and press 'Run simulation'.")
        return

    res = run["result"]
    procs = run["processes"]
    m = res["metrics"]
    st.caption(f"Algorithm: {ALGO_NAMES.get(res['algorithm'], res['algorithm'])}  |  "
               f"Memory strategy: {res['memory_strategy'].replace('_', ' ').title()}")
    c = st.columns(4)
    c[0].metric("Jobs", run["num_jobs"])
    c[1].metric("Makespan", m["makespan"])
    c[2].metric("Context switches", m["context_switches"])
    c[3].metric("Average waiting time", f"{m['avg_waiting']:.2f}")

    st.plotly_chart(gantt(procs, res["timeline"]), key="gantt", width="stretch")

    by_pid = {p["pid"]: p["name"] for p in procs}
    if res.get("waiting_for_memory"):
        names = ", ".join(by_pid.get(p, str(p)) for p in res["waiting_for_memory"])
        st.warning(f"Waited for memory before starting: {names}")
    if res.get("rejected"):
        names = ", ".join(by_pid.get(p, str(p)) for p in res["rejected"])
        st.error(f"Rejected (needs more memory than the total RAM): {names}")

    st.markdown("**Jobs**")
    df = pd.DataFrame(procs).rename(columns={
        "pid": "PID", "name": "Job", "workload_type": "Type", "arrival": "Arrival",
        "burst": "Burst", "memory_mb": "Memory (MB)", "priority": "Priority"})
    st.dataframe(df, hide_index=True, width="stretch")
