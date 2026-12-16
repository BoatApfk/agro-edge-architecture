from collections import deque
from datetime import datetime, timezone
import json
import random
import time
import paho.mqtt.client as mqtt

BROKER = "localhost"
PORT = 1883
TOPIC = "facility/zone1/drying-node-01/telemetry"

# Local ring buffer for offline edge resilience (stores up to 100 readings)
offline_buffer = deque(maxlen=100)
is_connected = False


def on_connect(client, userdata, flags, reason_code, properties=None):
    global is_connected
    if reason_code == 0:
        is_connected = True
        print(f"[Zone 1 Edge] Connected to Mosquitto at {BROKER}:{PORT}")
    else:
        is_connected = False


def on_disconnect(client, userdata, flags, reason_code, properties=None):
    global is_connected
    is_connected = False
    print("[Zone 1 Edge] Broker disconnected! Switching to local ring buffer...")


def generate_telemetry() -> dict:
    # Simulate tropical sun-drying floor conditions with occasional high humidity/rain spikes
    rain_spike = 1.0 if random.random() < 0.15 else 0.0
    humidity = round(random.uniform(78.0, 88.0) if rain_spike else random.uniform(42.0, 68.0), 1)
    temp = round(random.uniform(27.0, 31.0) if rain_spike else random.uniform(33.0, 41.5), 1)
    wind = round(random.uniform(1.2, 5.4), 1)

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "metrics": {
            "temperature_c": temp,
            "humidity_pct": humidity,
            "wind_speed_ms": wind,
            "rain_detected": rain_spike,
        },
    }


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.connect_async(BROKER, PORT, keepalive=30)
    client.loop_start()

    while True:
        reading = generate_telemetry()

        if is_connected:
            # Flush any buffered readings first
            while offline_buffer:
                buffered_msg = offline_buffer.popleft()
                client.publish(TOPIC, json.dumps(buffered_msg), qos=1)
                print(f"[Zone 1 Edge] Flushed buffered reading from {buffered_msg['timestamp']}")

            client.publish(TOPIC, json.dumps(reading), qos=1)
            print(f"[Zone 1 Edge] Published -> {reading['metrics']}")
        else:
            offline_buffer.append(reading)
            print(f"[Zone 1 Edge] OFFLINE BUFFER ({len(offline_buffer)}/100) -> {reading['metrics']}")

        time.sleep(3)


if __name__ == "__main__":
    main()