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



```powershell



### 1. Start Eclipse Mosquitto (Port `1883`)
```powershell
& "C:\Program Files\mosquitto\mosquitto.exe" -c C:\agro-edge-architecture\mosquitto\config\mosquitto.conf -v
```
*(Optional Docker alternative: `docker compose up -d mosquitto`)*

### step one
```
& "C:\Program Files\mosquitto\mosquitto.exe" -c C:\agro-edge-architecture\mosquitto\config\mosquitto.conf -v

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



## Design Decisions & Architecture Notes

### 1. Protocols & Data Formats
* **MQTT (`QoS 1`) — Edge to Broker:** Lightweight publish/subscribe protocol tailored for intermittent, off-grid connectivity. `QoS 1` (*at-least-once* delivery) guarantees critical rain and Harmattan dust alerts are not lost, while avoiding the 4-step handshake overhead of `QoS 2`.
* **HTTP REST (`Level 2`) — Services & UI:** Standardized request/response interface for `http_api` and `web_ui`. Resources are modeled as nouns (`/api/zones/{zone_id}/nodes/{node_id}`), HTTP verbs match intent (`GET` read, `POST` ingest, `PUT` configure), and responses use proper status codes (`200 OK`, `201 Created` with a `Location` header).
* **JSON Data Format:** Human-readable, schema-flexible, and natively supported by Python (`json`), FastAPI (`Pydantic`), and Swagger UI. The uniform payload (`timestamp` + `metrics`) enables automatic node discovery without modifying API code.

### 2. Microservice Decomposition & Internal Software Patterns
| Component | Role | Internal Software Pattern |
| :--- | :--- | :--- |
| **`edge_simulators/`** | Zone 1 (`drying-node-01`) & Zone 2 (`solar-node-01`) emulators | **Producer-Consumer / Event Loop + Bounded Ring Buffer (`deque(maxlen=100)`)** for offline resilience, plus an async MQTT callback (`on_message`) for actions. |
| **`mqtt_fetcher/`** | Collector & Reverse Action Bridge | **Publish-Subscribe Adapter / Translator** — listens on `facility/+/+/telemetry` (`QoS 1`), translates MQTT messages into HTTP `POST` calls, and publishes returned `actions` back to `facility/{zone_id}/{node_id}/action`. |
| **`http_api/`** | Data Manager & Rule Engine | **Layered REST Controller + In-Memory Repository + Rule Engine** — FastAPI routes handle `Pydantic` validation, update the in-memory zone/node store, evaluate live thresholds, and compute triggered actions. |
| **`web_ui/`** | Operator Dashboard | **Polling Client / MVC-style Presentation Layer** — Streamlit polls `GET /api/zones` and `GET /api/zones/{zone_id}/nodes` every 2 seconds and sends live configuration updates via `PUT /api/config/thresholds`. |

### 3. Bidirectional Interaction Flows
1. **`Telemetry` (Edge → Broker → Collector → Data Manager):** Edge nodes publish JSON to `facility/<zone_id>/<node_id>/telemetry` (`QoS 1`). `mqtt_fetcher` receives it via wildcard subscription and forwards it via `POST /api/zones/{zone_id}/nodes/{node_id}/telemetry`.
2. **`Read` (Data Manager → UI):** `web_ui` polls `GET /api/zones` and `GET /api/zones/{zone_id}/nodes` every 2 seconds to display live metrics, alerts, triggered actions, and rolling charts.
3. **`Configure` (UI → Data Manager):** Operators update thresholds in the Streamlit sidebar, triggering `PUT /api/config/thresholds` to reconfigure the rule engine live at runtime with zero restarts.
4. **`Action` (Data Manager → Collector → Broker → Edge):** On threshold breach, `http_api` returns `HTTP 201` with an `actions` list (`CLOSE_DRYING_COVER`, `ENABLE_VENTILATION`, `TRIGGER_PV_CLEANING_ALERT`). `mqtt_fetcher` publishes those commands to `facility/<zone_id>/<node_id>/action` (`QoS 1`), where the edge node's `on_message` callback executes them.

### 4. Verification & Testing Strategy
* **Stage 1 (API Standalone):** Start `http_api` natively and test `POST /api/zones/{zone_id}/nodes/{node_id}/telemetry` in Swagger UI (`/docs`) to verify `201 Created` and the `Location` header.
* **Stage 2 (Broker & Bidirectional Loop):** Start Mosquitto (`1883`), `mqtt_fetcher`, and both edge simulators; confirm `HTTP 201` forwarding logs in `mqtt_fetcher` and `>>> ACTION RECEIVED <<<` in simulator terminals.
* **Stage 3 (Live UI & Runtime Config):** Open Streamlit (`http://localhost:7071`), lower **Zone 1 Max Humidity (%)** to `40.0` in the sidebar, click **Apply Thresholds**, and confirm Zone 1 switches to `WARNING` and triggers `ENABLE_VENTILATION` end-to-end.
