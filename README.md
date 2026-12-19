# Dual-Zone Resilient Edge Architecture — Ghana Agro-Processing Facility

A hybrid **Event-Driven (MQTT / QoS 1)** and **Level 2 RESTful (FastAPI)** micro-architecture designed for off-grid agro-processing facilities in Ghana.

* **Zone 1 (Crop Sun-Drying Floor):** Monitors ambient temperature, humidity, wind speed, and rain detection to prevent fungal spoilage and rain damage.
* **Zone 2 (Solar Microgrid & Energy Infrastructure):** Monitors PM10 dust concentration, solar irradiance, panel voltage, and battery state of charge to detect Harmattan dust soiling and efficiency drops.

---

## Architecture Overview

This system implements a complete **bidirectional** control loop matching the reference three-layer IoT structure:

```text
IoT Edge Simulators (Python)  <── Telemetry / Action (MQTT, QoS 1) ──>  Mosquitto Broker
                                                                              │
                                                                    mqtt_fetcher (Bridge)
                                                                              │
                                                              HTTP POST / MQTT Action Publish
                                                                              ▼
Web UI (Streamlit) / Swagger  <── Read / Configure (HTTP REST) ──────>  http_api (FastAPI)




## How to Run Locally (Native with `uv`)

Open **5 separate PowerShell terminals** and run the following commands in order.

### 1. Start Eclipse Mosquitto (Port `1883`)
```powershell
& "C:\Program Files\mosquitto\mosquitto.exe" -c C:\agro-edge-architecture\mosquitto\config\mosquitto.conf -v
```
*(Optional Docker alternative: `docker compose up -d mosquitto`)*

### 2. Start `http_api` (Port `7070`)
```powershell
cd C:\agro-edge-architecture\http_api
uv run --no-project uvicorn main:app --host 127.0.0.1 --port 7070
```
* **Swagger UI (Interactive API Docs):** `http://127.0.0.1:7070/docs`

### 3. Start `mqtt_fetcher` (Bridge & Action Publisher)
```powershell
cd C:\agro-edge-architecture\mqtt_fetcher
uv run --no-project python fetcher.py
```

### 4. Start Edge Simulators
**Zone 1 (Crop Sun-Drying Floor):**
```powershell
cd C:\agro-edge-architecture\edge_simulators
uv run zone1_drying_sim.py
```

**Zone 2 (Solar Microgrid):**
```powershell
cd C:\agro-edge-architecture\edge_simulators
uv run zone2_solar_sim.py
```

### 5. Start `web_ui` (Port `7071`)
```powershell
cd C:\agro-edge-architecture\web_ui
uv run --no-project streamlit run app.py --server.port 7071
```
* **Operator Dashboard:** `http://localhost:7071`
