"""CPU tab. Owner: Ashweena."""
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

from frontend.api_client import BASE_URL
from frontend.colors import WORKLOAD_COLORS


def _gantt(processes: list[dict], timeline: list) -> go.Figure:
    """One row per job; each bar is one time slice on the CPU."""
    jobs = {p["pid"]: p for p in processes}
    figure = go.Figure()
    for pid, start, end in timeline:
        job = jobs[pid]
        figure.add_bar(base=[start], x=[end - start], y=[job["name"]], orientation="h",
                       marker={"color": WORKLOAD_COLORS[job["workload_type"]]},
                       hovertemplate=f'{job["name"]}<br>{start} to {end}<br>'
                                     f'burst {job["burst"]}<extra></extra>')
    figure.update_layout(title="Gantt chart", barmode="overlay", showlegend=False,
                         height=150 + 35 * len(processes),
                         xaxis_title="Time units",
                         yaxis={"autorange": "reversed", "dtick": 1})
    return figure


def _show_nice_demo() -> None:
    seconds = st.slider("Demo duration (seconds)", 1, 10, 5)
    if not st.button("Run nice demo"):
        return
    try:
        with st.spinner("Running..."):
            reply = requests.post(f"{BASE_URL}/api/demo/nice",
                                  json={"seconds": seconds}, timeout=30)
            reply.raise_for_status()
            data = reply.json()
    except requests.RequestException as e:
        st.error(f"Demo failed: {e}")
        return
    if not data["available"]:
        st.warning(data["reason"])
        return
    table = pd.DataFrame(data["results"])
    st.bar_chart(table.set_index("nice")["share_pct"])
    st.dataframe(table, hide_index=True)


def render(result: dict | None = None) -> None:
    if not result:
        st.info("Choose settings in the sidebar and press Run")
    else:
        settings = st.session_state["settings"]
        timeline = result["timeline"]
        st.plotly_chart(_gantt(result["processes"], timeline), key="gantt")
        st.write(f'Algorithm: {settings["algorithm"]}, quantum {settings["quantum"]}, '
                 f'{result["metrics"]["context_switches"]} context switches')
        st.dataframe(pd.DataFrame(result["processes"]), hide_index=True)
    with st.expander("Real priority demo"):
        _show_nice_demo()
