"""Live System tab: real CPU and RAM of this Ubuntu machine."""
import time

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend import api_client


def _gauge(title: str, value: float) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=value, number={"suffix": "%"}, title={"text": title},
        gauge={"axis": {"range": [0, 100]}}))
    fig.update_layout(height=230, margin=dict(l=20, r=20, t=50, b=10))
    return fig


def _stress_panel() -> None:
    with st.expander("Stress test (uses real CPU and RAM, use carefully)"):
        st.warning("This VM has limited RAM. Keep the values small. "
                   "The test stops by itself after the chosen time.")
        confirm = st.checkbox("I understand, allow starting a stress test")
        c = st.columns(4)
        cpu = c[0].slider("CPU workers", 0, 2, 1)
        vm = c[1].slider("Memory workers", 0, 1, 0)
        vm_mb = c[2].slider("Memory per worker (MB)", 128, 1024, 256, step=128)
        seconds = c[3].slider("Duration (s)", 5, 30, 10)
        b1, b2 = st.columns(2)
        try:
            if b1.button("Start stress test", disabled=not confirm):
                st.info(str(api_client.start_stress(cpu, vm, vm_mb, seconds)))
            if b2.button("Stop stress test"):
                st.info(str(api_client.stop_stress()))
        except api_client.ApiError as e:
            st.error(str(e))


def render() -> None:
    st.subheader("Live system (this machine)")
    c = st.columns([1, 1, 4])
    refresh = c[0].button("Refresh now")
    auto = c[1].checkbox("Auto refresh")

    if refresh or auto or "live" not in st.session_state:
        try:
            st.session_state["live"] = api_client.system_live()
            cpu = st.session_state["live"].get("cpu_percent")
            if cpu is not None:
                hist = st.session_state.setdefault("cpu_history", [])
                hist.append(cpu)
                del hist[:-60]
        except api_client.ApiError as e:
            st.error(str(e))
            return

    s = st.session_state["live"]
    g = st.columns(2)
    if s.get("cpu_percent") is not None:
        g[0].plotly_chart(_gauge("CPU", s["cpu_percent"]), key="g_cpu", width="stretch")
    if s.get("ram_percent") is not None:
        g[1].plotly_chart(_gauge("RAM", s["ram_percent"]), key="g_ram", width="stretch")

    m = st.columns(3)
    if s.get("ram_used_mb") is not None and s.get("ram_total_mb") is not None:
        m[0].metric("RAM used", f"{s['ram_used_mb']:,} / {s['ram_total_mb']:,} MB")
    if s.get("swap_percent") is not None:
        m[1].metric("Swap used", f"{s['swap_percent']}%")
    if s.get("load_avg"):
        m[2].metric("Load average (1, 5, 15 min)", " / ".join(f"{x:.2f}" for x in s["load_avg"]))

    if s.get("per_core"):
        cores = pd.DataFrame({"CPU %": s["per_core"]},
                             index=[f"Core {i}" for i in range(len(s["per_core"]))])
        st.markdown("**Per-core CPU usage**")
        st.bar_chart(cores)
    hist = st.session_state.get("cpu_history", [])
    if len(hist) > 1:
        st.markdown("**CPU % over the last refreshes**")
        st.line_chart(pd.DataFrame({"CPU %": hist}))

    with st.expander("Raw response from /api/system/live"):
        st.json(s)
    _stress_panel()

    if auto:
        time.sleep(2)
        st.rerun()
