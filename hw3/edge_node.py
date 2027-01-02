import json
import threading
import time
import traceback
import uuid

import adafruit_dht
import paho.mqtt.client as mqtt
import requests
from board import D4


def publisher(client, topic, payload):
    client.publish(topic, json.dumps(payload))
    print("Message Published!\n")


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code != 0:
        return

    client.subscribe(userdata["config_subscriber_topic"])

    try:
        response = requests.get(
            f"{userdata['server_url']}/config/{userdata['mac_address']}",
            timeout=5,
        )
        response.raise_for_status()
        config = response.json()

    except requests.RequestException as e:
        print(f"Configuration request failed: {e}")
        return

    with userdata["lock"]:
        userdata["sampling_interval"] = config["sampling_interval"]
        userdata["temp_threshold"] = config["temp_threshold"]

    userdata["config_ready"].set()


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload)
        sampling_interval = payload["sampling_interval"]
        temp_threshold = payload["temp_threshold"]
    except (ValueError, KeyError, TypeError) as e:
        print(f"Invalid configuration message: {e}")
        return

    if type(sampling_interval) not in (int, float) or not 1 <= sampling_interval <= 30:
        print("Invalid sampling interval value")
        return

    if not isinstance(temp_threshold, float):
        print("Invalid temperature value")
        return

    with userdata["lock"]:
        if sampling_interval != userdata.get("sampling_interval"):
            print(f"Sampling interval: {userdata.get('sampling_interval')} -> {sampling_interval}")
        if temp_threshold != userdata.get("temp_threshold"):
            print(f"Temperature threshold: {userdata.get('temp_threshold')} -> {temp_threshold}")
        userdata["sampling_interval"] = sampling_interval
        userdata["temp_threshold"] = temp_threshold

    userdata["config_ready"].set()
    print("Valid message")


def main():
    lock = threading.Lock()

    broker = "broker.emqx.io"
    port = 1883

    dht_device = adafruit_dht.DHT11(D4, use_pulseio=True)

    mac_hex = f"{uuid.getnode():012x}"
    mac_address = ":".join(mac_hex[i : i + 2] for i in range(0, 12, 2))

    publisher_topic = "ecai27/group8/telemetry"
    subscriber_topic = f"ecai27/group8/config/{mac_address}"

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

    config = {
        "server_url": "https://e584b0e3-c476-4447-b234-29cccdd31031.deepnoteproject.com:443",
        "mac_address": mac_address,
        "config_subscriber_topic": subscriber_topic,
        "lock": lock,
        "config_ready": threading.Event(),
    }

    client.user_data_set(config)

    client.on_connect = on_connect
    client.on_message = on_message

    try:
        client.connect(broker, port)
        client.loop_start()
        config["config_ready"].wait()
        while True:
            try:

                with lock:
                    sampling_interval = config["sampling_interval"]
                    temp_threshold = config["temp_threshold"]

                temperature = dht_device.temperature
                humidity = dht_device.humidity

                timestamp = int(time.time() * 1000)

                payload = {
                    "mac_address": mac_address,
                    "timestamp_ms": timestamp,
                    "temperature": temperature,
                    "humidity": humidity,
                    "config": {
                        "sampling_interval": sampling_interval,
                        "temp_threshold": temp_threshold,
                    },
                }

                publisher(client, publisher_topic, payload)
            except Exception as e:
                print("[ERROR]", repr(e), flush=True)
                traceback.print_exc()

            time.sleep(sampling_interval)

    except KeyboardInterrupt:
        print("\n[DEBUG] Program interrupted")

    finally:
        dht_device.exit()
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
