from collections import deque
from datetime import datetime, timezone
import json
import random
import time
import paho.mqtt.client as mqtt

BROKER = "localhost"
PORT = 1883
TELEMETRY_TOPIC = "facility/zone2/solar-node-01/telemetry"
ACTION_TOPIC = "facility/zone2/solar-node-01/action"

offline_buffer = deque(maxlen=100)
is_connected = False


def on_connect(client, userdata, flags, reason_code, properties=None):
    global is_connected
    if reason_code == 0:
        is_connected = True
        print(f"[Zone 2 Edge] Connected to Mosquitto at {BROKER}:{PORT}")
        client.subscribe(ACTION_TOPIC, qos=1)
        print(f"[Zone 2 Edge] Listening for actions on: {ACTION_TOPIC} (QoS 1)")
    else:
        is_connected = False


def on_disconnect(client, userdata, flags, reason_code, properties=None):
    global is_connected
    is_connected = False
    print("[Zone 2 Edge] Broker disconnected! Switching to local ring buffer...")


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        actions = payload.get("actions", [])
        for action in actions:
            print(f"[Zone 2 Edge] >>> ACTION RECEIVED: {action} <<<")
    except json.JSONDecodeError:
        print(f"[Zone 2 Edge] Invalid JSON action on {msg.topic}")


def generate_telemetry() -> dict:
    # Simulate Harmattan dust soiling events causing voltage drop under high irradiance
    dust_storm = random.random() < 0.25
    pm10 = round(random.uniform(165.0, 290.0) if dust_storm else random.uniform(35.0, 110.0), 1)
    irradiance = round(random.uniform(720.0, 950.0), 1)
    panel_voltage = round(random.uniform(15.2, 17.5) if dust_storm else random.uniform(22.5, 24.8), 2)
    battery_soc = round(random.uniform(68.0, 94.0), 1)

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "metrics": {
            "pm10_ugm3": pm10,
            "irradiance_wm2": irradiance,
            "panel_voltage_v": panel_voltage,
            "battery_soc_pct": battery_soc,
        },
    }


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    client.connect_async(BROKER, PORT, keepalive=30)
    client.loop_start()

    while True:
        reading = generate_telemetry()

        if is_connected:
            while offline_buffer:
                buffered_msg = offline_buffer.popleft()
                client.publish(TELEMETRY_TOPIC, json.dumps(buffered_msg), qos=1)
                print(f"[Zone 2 Edge] Flushed buffered reading from {buffered_msg['timestamp']}")

            client.publish(TELEMETRY_TOPIC, json.dumps(reading), qos=1)
            print(f"[Zone 2 Edge] Published -> {reading['metrics']}")
        else:
            offline_buffer.append(reading)
            print(f"[Zone 2 Edge] OFFLINE BUFFER ({len(offline_buffer)}/100) -> {reading['metrics']}")

        time.sleep(3)


if __name__ == "__main__":
    main()