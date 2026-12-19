import os
import time
import pandas as pd
import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:7070")

st.set_page_config(
    page_title="Dual-Zone Agro-Edge Monitor",
    layout="wide",
)

st.title("Dual-Zone Resilient Edge Monitor — Ghana Agro-Processing")
st.caption("Hybrid Event-Driven (MQTT) + Level 2 RESTful Micro-Architecture")

# --- Sidebar: Runtime Configuration (Configure Arrow) ---
with st.sidebar:
    st.header("Runtime Configuration")
    st.caption("Update alert thresholds live via `PUT /api/config/thresholds`")
    try:
        cfg_resp = requests.get(f"{API_BASE_URL}/api/config/thresholds", timeout=3)
        current_cfg = cfg_resp.json().get("thresholds", {})
    except Exception:
        current_cfg = {
            "zone1_max_humidity_pct": 75.0,
            "zone2_max_pm10_ugm3": 150.0,
            "zone2_min_irradiance_wm2": 600.0,
            "zone2_min_panel_voltage_v": 18.0,
        }

    with st.form("threshold_form"):
        z1_hum = st.number_input(
            "Zone 1 Max Humidity (%)",
            min_value=0.0,
            max_value=100.0,
            value=float(current_cfg.get("zone1_max_humidity_pct", 75.0)),
            step=1.0,
        )
        z2_pm10 = st.number_input(
            "Zone 2 Max PM10 (µg/m³)",
            min_value=0.0,
            value=float(current_cfg.get("zone2_max_pm10_ugm3", 150.0)),
            step=5.0,
        )
        z2_irr = st.number_input(
            "Zone 2 Min Irradiance (W/m²)",
            min_value=0.0,
            value=float(current_cfg.get("zone2_min_irradiance_wm2", 600.0)),
            step=10.0,
        )
        z2_volt = st.number_input(
            "Zone 2 Min Panel Voltage (V)",
            min_value=0.0,
            value=float(current_cfg.get("zone2_min_panel_voltage_v", 18.0)),
            step=0.5,
        )
        submitted = st.form_submit_button("Apply Thresholds")
        if submitted:
            payload = {
                "zone1_max_humidity_pct": z1_hum,
                "zone2_max_pm10_ugm3": z2_pm10,
                "zone2_min_irradiance_wm2": z2_irr,
                "zone2_min_panel_voltage_v": z2_volt,
            }
            try:
                put_resp = requests.put(
                    f"{API_BASE_URL}/api/config/thresholds",
                    json=payload,
                    timeout=3,
                )
                if put_resp.status_code == 200:
                    st.success("Thresholds updated live!")
                else:
                    st.error(f"Update failed: HTTP {put_resp.status_code}")
            except Exception as exc:
                st.error(f"API error: {exc}")

# --- Main Dashboard: Live Zones & Nodes (Read Arrow) ---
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
                if node.get("alerts"):
                    for alert in node["alerts"]:
                        st.warning(alert)
                else:
                    st.success("All parameters within nominal thresholds")

                actions = node.get("actions", [])
                if actions:
                    st.info(f"Triggered Edge Actions: {', '.join(actions)}")

                st.json(node["latest_metrics"])

                if len(node["history"]) > 1:
                    df = pd.DataFrame(node["history"])
                    numeric_cols = [c for c in df.columns if c != "timestamp"]
                    st.line_chart(df.set_index("timestamp")[numeric_cols])

time.sleep(2)
st.rerun()