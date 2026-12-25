"""Live system tab. Owner: Aiman."""
import time

import plotly.graph_objects as go
import requests
import streamlit as st

from frontend.api_client import BASE_URL

API = f"{BASE_URL}/api"


def _gauge(title: str, value: float) -> go.Figure:
    figure = go.Figure(go.Indicator(mode="gauge+number", value=value,
                                    title={"text": title},
                                    gauge={"axis": {"range": [0, 100]}}))
    return figure.update_layout(height=250)


def render(result: dict | None = None) -> None:
    st.button("Refresh")
    auto = st.checkbox("Auto refresh every 2 seconds")
    try:
        stats = requests.get(f"{API}/system/live", timeout=5).json()
    except requests.RequestException:
        st.error("Backend is offline. Start it: uvicorn api.main:app --reload")
        return

    left, right = st.columns(2)
    left.plotly_chart(_gauge("CPU %", stats["cpu_percent"]))
    right.plotly_chart(_gauge("RAM %", stats["ram_percent"]))
    st.write(f'Swap: {stats["swap_percent"]}%, load average: {stats["load_avg"]}')
    st.bar_chart({"CPU % per core": stats["per_core"]})

    history = st.session_state.setdefault("cpu_history", [])
    history.append(stats["cpu_percent"])
    del history[:-60]
    st.line_chart({"CPU % (last 60 samples)": history})

    st.subheader("Stress test")
    st.warning("This makes the machine busy. Save your work first.")
    body = {"cpu": st.slider("CPU workers", 0, 4, 2),
            "vm": st.slider("Memory workers", 0, 2, 1),
            "vm_mb": st.slider("Memory per worker (MB)", 64, 2048, 512, 64),
            "seconds": st.slider("Duration (seconds)", 1, 60, 20)}
    if st.button("Start"):
        reply = requests.post(f"{API}/system/stress", json=body, timeout=10)
        data = reply.json()
        if not reply.ok:
            st.error(data["detail"])
        elif not data["available"]:
            st.warning(data["reason"])
        else:
            st.success("Stress test started")
    if st.button("Stop"):
        requests.post(f"{API}/system/stress/stop", timeout=10)

    if auto:
        time.sleep(2)
        st.rerun()
