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