# Web UI (Operator Dashboard)

Real-time Streamlit dashboard polling the HTTP API every 2 seconds.

* **Live Monitoring (`Read` arrow):** Displays two-column status cards, active warnings, triggered edge actions, raw JSON metrics, and rolling line charts for Zone 1 and Zone 2.
* **Runtime Configuration (`Configure` arrow):** Sidebar form to read (`GET`) and update (`PUT /api/config/thresholds`) all four alert thresholds live without restarting services.