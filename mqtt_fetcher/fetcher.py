import json
import os
import time
import paho.mqtt.client as mqtt
import requests

BROKER = os.getenv("MQTT_BROKER", "127.0.0.1")
PORT = int(os.getenv("MQTT_PORT", 1883))
API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:7070")
TOPIC = "facility/+/+/telemetry"


def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"[MQTT Fetcher] Connected to broker {BROKER}:{PORT} (rc={reason_code})")
    client.subscribe(TOPIC, qos=1)
    print(f"[MQTT Fetcher] Subscribed to wildcard topic: {TOPIC} (QoS 1)")


def on_message(client, userdata, msg):
    topic_parts = msg.topic.split("/")
    # Expected format: facility/<zone_id>/<node_id>/telemetry
    if len(topic_parts) != 4:
        print(f"[MQTT Fetcher] Ignoring malformed topic: {msg.topic}")
        return

    zone_id = topic_parts[1]
    node_id = topic_parts[2]

    try:
        payload = json.loads(msg.payload.decode("utf-8"))
    except json.JSONDecodeError:
        print(f"[MQTT Fetcher] Invalid JSON on {msg.topic}")
        return

    target_url = f"{API_BASE_URL}/api/zones/{zone_id}/nodes/{node_id}/telemetry"
    try:
        res = requests.post(target_url, json=payload, timeout=5)
        print(f"[MQTT Fetcher] Forwarded {zone_id}/{node_id} -> HTTP {res.status_code}")

        # --- Action Loop: Publish commands back to edge node if alerts fired ---
        if res.status_code == 201:
            body = res.json()
            actions = body.get("actions", [])
            if actions:
                action_topic = f"facility/{zone_id}/{node_id}/action"
                action_payload = {
                    "timestamp": payload.get("timestamp"),
                    "actions": actions,
                }
                client.publish(action_topic, json.dumps(action_payload), qos=1)
                print(
                    f"[MQTT Fetcher] Published action to {action_topic}: {actions}"
                )
    except requests.RequestException as exc:
        print(f"[MQTT Fetcher] Failed to reach HTTP API: {exc}")


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message

    while True:
        try:
            client.connect(BROKER, PORT, keepalive=60)
            client.loop_forever()
        except Exception as e:
            print(f"[MQTT Fetcher] Broker unreachable ({e}), retrying in 3s...")
            time.sleep(3)


if __name__ == "__main__":
    main()