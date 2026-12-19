# Dual-Zone Resilient Edge Architecture — Ghana Agro-Processing Facility

## Scenario & Problem Statement
Off-grid agro-processing facilities in Ghana operate with intermittent connectivity and face two continuous operational hazards:
* **Zone 1 (Crop Sun-Drying Floor):** Sudden rain spikes and high ambient humidity cause fungal spoilage and post-harvest crop loss.
* **Zone 2 (Solar Microgrid & Energy Infrastructure):** Harmattan dust accumulation (PM10 soiling) degrades photovoltaic panel voltage and efficiency under high solar irradiance.

## Project Goals
* **Resilient Telemetry:** Deliver continuous sensor data using **MQTT (QoS 1)** paired with a bounded local ring buffer (`deque(maxlen=100)`) so edge nodes do not lose readings during broker disconnects.
* **Decoupled Microservices:** Separate protocol bridging (`mqtt_fetcher`), state & rule evaluation (`http_api`), and operator visualization (`web_ui`).
* **Level 2 RESTful Management:** Expose resource-oriented endpoints (`GET`, `POST`, `PUT`) with standard HTTP status codes (`200`, `201`) and `Location` headers.
* **Closed-Loop Control:** Support both automated **Action** commands pushed back to edge nodes and live runtime **Configure** updates without restarting services.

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
