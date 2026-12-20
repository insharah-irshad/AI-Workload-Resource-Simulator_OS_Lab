"""Dashboard shell. Owner: Insharah."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from frontend import api_client

st.set_page_config(page_title="AI Workload Resource Simulator", layout="wide")
st.title("AI Workload Resource Simulator")

try:
    api_client.health()
    st.success("Backend is online.")
except Exception:
    st.error("Backend not reachable. Start it with: uvicorn api.main:app --reload")

st.info("Dashboard coming soon: CPU, Memory, Metrics, Compare and Live System tabs.")
