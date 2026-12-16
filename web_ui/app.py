import os
import time
import pandas as pd
import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://http_api:7070")

st.set_page_config(
    page_title="Dual-Zone Agro-Edge Monitor",
    layout="wide",
)

st.title("Dual-Zone Resilient Edge Monitor — Ghana Agro-Processing")
st.caption("Hybrid Event-Driven (MQTT) + Level 2 RESTful Micro-Architecture")

try:
    zones_resp = requests.get(f"{API_BASE_URL}/api/zones", timeout=3)
    zones_data = zones_resp.json().get("zones", {})
except Exception as e:
    st.error(f"Cannot connect to HTTP API at {API_BASE_URL}: {e}")
    st.stop()

col1, col2 = st.columns(2)

for idx, (zone_id, col) in enumerate(zip(["zone1", "zone2"], [col1, col2])):
    with col:
        z_info = zones_data.get(zone_id, {})
        st.subheader(f"{zone_id.upper()}: {z_info.get('name', zone_id)}")
        st.metric(
            label="Active Edge Nodes",
            value=z_info.get("active_nodes", 0),
            delta=f"{z_info.get('warnings', 0)} Warnings",
            delta_color="inverse" if z_info.get("warnings", 0) > 0 else "normal",
        )

        nodes_resp = requests.get(f"{API_BASE_URL}/api/zones/{zone_id}/nodes", timeout=3)
        nodes = nodes_resp.json().get("nodes", {})

        if not nodes:
            st.info("Waiting for edge telemetry on MQTT...")
            continue

        for node_id, node in nodes.items():
            with st.expander(f"Node: {node_id} — Status: {node['status'].upper()}", expanded=True):
                if node["alerts"]:
                    for alert in node["alerts"]:
                        st.warning(alert)
                else:
                    st.success("All parameters within nominal thresholds")

                st.json(node["latest_metrics"])

                if len(node["history"]) > 1:
                    df = pd.DataFrame(node["history"])
                    numeric_cols = [c for c in df.columns if c != "timestamp"]
                    st.line_chart(df.set_index("timestamp")[numeric_cols])

time.sleep(2)
st.rerun()