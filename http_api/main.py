from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException, Response, status
from pydantic import BaseModel, Field
import uvicorn

app = FastAPI(
    title="Dual-Zone Agro-Processing Edge API",
    description="Level 2 REST API for Crop Sun-Drying (Zone 1) and Solar Microgrid (Zone 2)",
    version="1.1.0",
)

# In-memory state store: zones -> zone_id -> nodes -> node_id
facility_state: Dict[str, Dict[str, Any]] = {
    "zone1": {"name": "Crop Sun-Drying Floor", "nodes": {}},
    "zone2": {"name": "Solar Microgrid & Energy Infrastructure", "nodes": {}},
}

# Dynamic runtime configuration (replaces hardcoded alert thresholds)
threshold_config: Dict[str, float] = {
    "zone1_max_humidity_pct": 75.0,
    "zone2_max_pm10_ugm3": 150.0,
    "zone2_min_irradiance_wm2": 600.0,
    "zone2_min_panel_voltage_v": 18.0,
}


class TelemetryPayload(BaseModel):
    timestamp: Optional[str] = None
    metrics: Dict[str, float] = Field(..., description="Sensor key-value readings")


class ThresholdConfigUpdate(BaseModel):
    zone1_max_humidity_pct: Optional[float] = Field(None, ge=0, le=100)
    zone2_max_pm10_ugm3: Optional[float] = Field(None, ge=0)
    zone2_min_irradiance_wm2: Optional[float] = Field(None, ge=0)
    zone2_min_panel_voltage_v: Optional[float] = Field(None, ge=0)


def evaluate_node_status(zone_id: str, metrics: Dict[str, float]) -> Dict[str, Any]:
    """Computes domain-specific resilience alerts and recommended edge actions."""
    alerts: List[str] = []
    actions: List[str] = []
    node_status = "nominal"

    if zone_id == "zone1":
        if metrics.get("rain_detected", 0) > 0:
            alerts.append("RAIN_DETECTED: Cover crop drying floor immediately")
            actions.append("CLOSE_DRYING_COVER")
        if metrics.get("humidity_pct", 0) > threshold_config["zone1_max_humidity_pct"]:
            alerts.append(
                f"HIGH_HUMIDITY: Fungal spoilage risk (>{threshold_config['zone1_max_humidity_pct']}%)"
            )
            actions.append("ENABLE_VENTILATION")

    elif zone_id == "zone2":
        pm10 = metrics.get("pm10_ugm3", 0)
        panel_v = metrics.get("panel_voltage_v", 24.0)
        irradiance = metrics.get("irradiance_wm2", 0)

        if pm10 > threshold_config["zone2_max_pm10_ugm3"]:
            alerts.append(
                f"HEAVY_DUST_SOILING: PM10 at {pm10} ug/m3 (>{threshold_config['zone2_max_pm10_ugm3']})"
            )
            actions.append("TRIGGER_PV_CLEANING_ALERT")
        if (
            irradiance > threshold_config["zone2_min_irradiance_wm2"]
            and panel_v < threshold_config["zone2_min_panel_voltage_v"]
        ):
            alerts.append("EFFICIENCY_DROP: High irradiance with low panel voltage")
            actions.append("TRIGGER_PV_CLEANING_ALERT")

    if alerts:
        node_status = "warning"

    # Deduplicate actions while preserving order
    unique_actions = list(dict.fromkeys(actions))
    return {"status": node_status, "alerts": alerts, "actions": unique_actions}


# --- Runtime Configuration Endpoints (Configure Arrow) ---

@app.get("/api/config/thresholds", status_code=status.HTTP_200_OK)
def get_thresholds():
    """Retrieve current dynamic alert thresholds."""
    return {"thresholds": threshold_config}


@app.put("/api/config/thresholds", status_code=status.HTTP_200_OK)
def update_thresholds(update: ThresholdConfigUpdate):
    """Update one or more alert thresholds at runtime without restarting services."""
    changes = update.model_dump(exclude_none=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No threshold fields provided")
    threshold_config.update(changes)
    return {"message": "Thresholds updated", "thresholds": threshold_config}


# --- Zone & Node Endpoints (Read & Telemetry Arrows) ---

@app.get("/api/zones", status_code=status.HTTP_200_OK)
def list_zones():
    """Retrieve summary of all zones and active node counts."""
    summary = {}
    for z_id, z_data in facility_state.items():
        nodes = z_data["nodes"]
        warning_count = sum(1 for n in nodes.values() if n["status"] == "warning")
        summary[z_id] = {
            "name": z_data["name"],
            "active_nodes": len(nodes),
            "warnings": warning_count,
        }
    return {"zones": summary}


@app.get("/api/zones/{zone_id}/nodes", status_code=status.HTTP_200_OK)
def list_zone_nodes(zone_id: str):
    """Retrieve all auto-discovered nodes within a specific zone."""
    if zone_id not in facility_state:
        raise HTTPException(status_code=404, detail=f"Zone '{zone_id}' not found")
    return {
        "zone_id": zone_id,
        "zone_name": facility_state[zone_id]["name"],
        "nodes": facility_state[zone_id]["nodes"],
    }


@app.get("/api/zones/{zone_id}/nodes/{node_id}", status_code=status.HTTP_200_OK)
def get_node_details(zone_id: str, node_id: str):
    """Retrieve latest state and historical telemetry buffer for a single node."""
    if zone_id not in facility_state:
        raise HTTPException(status_code=404, detail=f"Zone '{zone_id}' not found")
    nodes = facility_state[zone_id]["nodes"]
    if node_id not in nodes:
        raise HTTPException(status_code=404, detail=f"Node '{node_id}' not found in '{zone_id}'")
    return nodes[node_id]


@app.post("/api/zones/{zone_id}/nodes/{node_id}/telemetry", status_code=status.HTTP_201_CREATED)
def ingest_telemetry(zone_id: str, node_id: str, payload: TelemetryPayload, response: Response):
    """Ingest telemetry, auto-register node, evaluate rules, and return recommended actions."""
    if zone_id not in facility_state:
        facility_state[zone_id] = {"name": f"Dynamic Zone {zone_id}", "nodes": {}}

    ts = payload.timestamp or datetime.now(timezone.utc).isoformat()
    health = evaluate_node_status(zone_id, payload.metrics)

    nodes = facility_state[zone_id]["nodes"]
    if node_id not in nodes:
        nodes[node_id] = {
            "node_id": node_id,
            "zone_id": zone_id,
            "status": health["status"],
            "alerts": health["alerts"],
            "actions": health["actions"],
            "last_seen": ts,
            "latest_metrics": payload.metrics,
            "history": [],
        }
    else:
        nodes[node_id]["status"] = health["status"]
        nodes[node_id]["alerts"] = health["alerts"]
        nodes[node_id]["actions"] = health["actions"]
        nodes[node_id]["last_seen"] = ts
        nodes[node_id]["latest_metrics"] = payload.metrics

    # Keep last 50 readings per node in memory
    nodes[node_id]["history"].append({"timestamp": ts, **payload.metrics})
    if len(nodes[node_id]["history"]) > 50:
        nodes[node_id]["history"].pop(0)

    # Level 2 REST: Set Location header pointing to the resource URI
    response.headers["Location"] = f"/api/zones/{zone_id}/nodes/{node_id}"
    return {
        "message": "Telemetry recorded",
        "resource_uri": f"/api/zones/{zone_id}/nodes/{node_id}",
        "status": health["status"],
        "alerts": health["alerts"],
        "actions": health["actions"],
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=7070, reload=False)