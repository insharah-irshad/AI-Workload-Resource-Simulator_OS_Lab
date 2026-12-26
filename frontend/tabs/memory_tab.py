"""Memory tab: memory map, fragmentation, free / retry / compact, and paging."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend import api_client
from frontend.colors import FALLBACK_COLOR, FREE_MEMORY_COLOR, WORKLOAD_COLORS


# ------------------------------------------------------------------ drawing
def _segments(mem: dict, by_pid: dict) -> list[dict]:
    segs = []
    for b in mem["blocks"]:
        p = by_pid.get(b["pid"], {})
        segs.append({"start": b["start"], "size": b["size"],
                     "label": p.get("name", f"PID {b['pid']}"),
                     "color": WORKLOAD_COLORS.get(p.get("workload_type"), FALLBACK_COLOR),
                     "text": "white"})
    for h in mem["free_blocks"]:
        segs.append({"start": h["start"], "size": h["size"], "label": "free",
                     "color": FREE_MEMORY_COLOR, "text": "#374151"})
    return sorted(segs, key=lambda s: s["start"])


def _bar(mem: dict, by_pid: dict, title: str) -> go.Figure:
    fig = go.Figure()
    for s in _segments(mem, by_pid):
        fig.add_trace(go.Bar(
            x=[s["size"]], y=[""], orientation="h", showlegend=False,
            marker=dict(color=s["color"], line=dict(color="white", width=2)),
            text=f"{s['label']}<br>{s['size']:,} MB", textposition="inside",
            insidetextanchor="middle", textfont=dict(color=s["text"]),
            hovertemplate=(f"{s['label']}<br>start {s['start']:,} MB"
                           f"<br>size {s['size']:,} MB<extra></extra>")))
    fig.update_layout(
        barmode="stack", height=170, title=title, margin=dict(l=0, r=0, t=40, b=0),
        xaxis=dict(range=[0, mem["total_mb"]], title="Memory (MB)"), yaxis=dict(visible=False))
    return fig


def _cards(mem: dict) -> None:
    c = st.columns(5)
    c[0].metric("Used", f"{mem['used_mb']:,} MB")
    c[1].metric("Free", f"{mem['free_mb']:,} MB")
    c[2].metric("Largest free hole", f"{mem['largest_free_mb']:,} MB")
    c[3].metric("External fragmentation", f"{mem['external_fragmentation_pct']}%")
    c[4].metric("Utilization", f"{mem['utilization_pct']}%")


def _waiting(mem: dict, by_pid: dict) -> None:
    if not mem["waiting_pids"]:
        return
    st.markdown("**Jobs waiting for memory**")
    rows = [{"Job": by_pid[p]["name"], "Type": by_pid[p]["workload_type"],
             "Needs (MB)": by_pid[p]["memory_mb"]} for p in mem["waiting_pids"]]
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    for p in mem["waiting_pids"]:               # the key insight of the project
        need = by_pid[p]["memory_mb"]
        if mem["largest_free_mb"] < need <= mem["free_mb"]:
            st.warning(
                f"{by_pid[p]['name']} needs {need:,} MB. {mem['free_mb']:,} MB is free in "
                f"total, but the largest hole is only {mem['largest_free_mb']:,} MB. "
                "This is external fragmentation. Try compaction.")


# ------------------------------------------------------------------ actions
def _actions(mem: dict, by_pid: dict) -> None:
    st.markdown("#### Try it: finish jobs, retry waiting jobs, compact")
    allocated = [b["pid"] for b in mem["blocks"]]
    chosen = st.multiselect(
        "Jobs that finish (their memory is freed)", allocated,
        format_func=lambda pid: by_pid.get(pid, {}).get("name", f"PID {pid}"))
    c1, c2, c3 = st.columns(3)
    try:
        if c1.button("Free selected jobs", disabled=not chosen):
            st.session_state["mem_snapshot"] = api_client.free_jobs(mem, chosen)
            st.session_state["mem_before_compact"] = None
            st.session_state["mem_message"] = "Freed: " + ", ".join(by_pid[p]["name"] for p in chosen)
            st.rerun()
        if c2.button("Retry waiting jobs", disabled=not mem["waiting_pids"]):
            jobs = [{"pid": p, "memory_mb": by_pid[p]["memory_mb"]} for p in mem["waiting_pids"]]
            new = api_client.admit_jobs(mem, jobs)
            st.session_state["mem_snapshot"] = new
            names = [by_pid[p]["name"] for p in new.get("admitted_pids", [])]
            st.session_state["mem_message"] = (
                "Loaded: " + ", ".join(names) if names
                else "No waiting job fits into a single hole.")
            st.rerun()
        if c3.button("Compact memory"):
            new = api_client.compact_memory(mem)
            st.session_state["mem_before_compact"] = mem
            st.session_state["mem_snapshot"] = new
            st.session_state["mem_message"] = (
                f"Compaction copied {new.get('moved_mb', 0):,} MB. "
                "All free memory is one hole now.")
            st.rerun()
    except api_client.ApiError as e:
        st.error(str(e))


# ------------------------------------------------------------------- paging
def _paging_section() -> None:
    with st.expander("Paging simulator (page replacement)"):
        ref_text = st.text_input("Reference string (numbers separated by commas)",
                                 "1,2,3,4,1,2,5,1,2,3,4,5")
        c1, c2 = st.columns(2)
        frames = c1.slider("Frames", 1, 8, 3)
        algo = c2.selectbox("Algorithm", ["fifo", "lru", "optimal"], format_func=str.upper)
        compare = st.checkbox("Compare all three algorithms")
        if not st.button("Run paging simulation"):
            return
        try:
            ref = [int(x) for x in ref_text.replace(" ", "").split(",") if x]
        except ValueError:
            st.error("Use whole numbers separated by commas, for example 1,2,3,1,2.")
            return
        try:
            res = api_client.simulate_paging(ref, frames, algo)
            m = st.columns(3)
            m[0].metric("Page faults", res["faults"])
            m[1].metric("Hits", res["hits"])
            m[2].metric("Fault rate", f"{res['fault_rate'] * 100:.1f}%")
            steps = pd.DataFrame([
                {"Step": i + 1, "Page": s["page"],
                 "Frames": " | ".join("-" if f is None else str(f) for f in s["frames"]),
                 "Result": "FAULT" if s["fault"] else "hit"}
                for i, s in enumerate(res["steps"])])
            st.dataframe(steps, hide_index=True)
            if compare:
                faults = {a.upper(): api_client.simulate_paging(ref, frames, a)["faults"]
                          for a in ("fifo", "lru", "optimal")}
                st.markdown(f"**Page faults with {frames} frames**")
                st.bar_chart(pd.DataFrame({"Page faults": faults}))
        except api_client.ApiError as e:
            st.error(str(e))


# --------------------------------------------------------------------- main
def render() -> None:
    run = st.session_state.get("run")
    mem = st.session_state.get("mem_snapshot")
    st.subheader("Memory map")
    message = st.session_state.pop("mem_message", None)
    if message:
        st.success(message)

    if run is None or mem is None:
        st.info("Run a simulation first. This tab shows how the generated jobs fit into RAM.")
    else:
        by_pid = {p["pid"]: p for p in run["processes"]}
        st.caption("Memory snapshot when all jobs arrive together. "
                   "Use the buttons below to see fragmentation appear and disappear.")
        _cards(mem)
        before = st.session_state.get("mem_before_compact")
        if before:
            st.plotly_chart(_bar(before, by_pid, "Before compaction"),
                            key="bar_before", width="stretch")
            st.plotly_chart(_bar(mem, by_pid, "After compaction"), key="bar_now", width="stretch")
        else:
            title = f"RAM map ({mem['strategy'].replace('_', ' ').title()}, {mem['total_mb']:,} MB)"
            st.plotly_chart(_bar(mem, by_pid, title), key="bar_now", width="stretch")
        _waiting(mem, by_pid)
        _actions(mem, by_pid)

    _paging_section()
