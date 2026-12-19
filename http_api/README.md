# HTTP API (Data Manager & Rule Engine)

FastAPI **Level 2 REST** service (`v1.1.0`) managing in-memory zone/node state, rule evaluation, and runtime configuration.

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/zones` | Summary of all zones, active node counts, and warning totals. |
| `GET` | `/api/zones/{zone_id}/nodes` | List all auto-discovered nodes in a zone. |
| `GET` | `/api/zones/{zone_id}/nodes/{node_id}` | Latest metrics, alerts, actions, and 50-sample history for one node. |
| `POST` | `/api/zones/{zone_id}/nodes/{node_id}/telemetry` | Ingest telemetry (`201 Created` + `Location` header) and return triggered actions. |
| `GET` | `/api/config/thresholds` | View current alert thresholds. |
| `PUT` | `/api/config/thresholds` | Update alert thresholds live at runtime (**Configure** arrow). |