# MQTT Fetcher (Collector & Action Bridge)

Bridges the MQTT broker and the FastAPI REST backend.

* Subscribes to the wildcard topic `facility/+/+/telemetry` (**QoS 1**).
* Parses `zone_id` and `node_id` from the topic and forwards JSON payloads via `POST /api/zones/{zone_id}/nodes/{node_id}/telemetry`.
* If the API responds with `HTTP 201` and a non-empty `actions` list, publishes those commands back to `facility/{zone_id}/{node_id}/action` (**QoS 1**).
* Supports `MQTT_BROKER`, `MQTT_PORT`, and `API_BASE_URL` environment variables (defaulting to `127.0.0.1`).