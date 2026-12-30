import json
import requests

import adafruit_dht
import time
import traceback
from board import D4

import paho.mqtt.client as mqtt

import uuid

import threading

from datetime import datetime
from zoneinfo import ZoneInfo



def publisher(client, topic, payload):
    client.publish(topic, json.dumps(payload))
    print("Message Published!\n")
    return
    


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code != 0:
        return

    client.subscribe(userdata["config_subscriber_topic"])

    try:
        response = requests.get(
            f"{userdata['server_url']}/config/{userdata['mac_address']}",
            timeout=5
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
    lock = userdata["lock"]

    payload = json.loads(msg.payload.decode("utf-8"))

    new_temp_threshold = payload["temp_threshold"]
    new_sampling_interval = payload["sampling_interval"]

    if (new_sampling_interval < 1 or new_sampling_interval > 30):
        print("Invalid sampling interval value")
        return
    
    if not(isinstance(new_temp_threshold, float)):
        print("Invalid Temperature Value")
        return

    if(new_sampling_interval != userdata["sampling_interval"]):
        print(f"Sampling Interval: {userdata["sampling_interval"]}->{new_sampling_interval}\n")
    if(new_temp_threshold != userdata["temp_threshold"]):
        print(f"Temperature Threshold: {userdata["temp_threshold"]}->{new_temp_threshold}\n")
    with lock:
        userdata["sampling_interval"] = new_sampling_interval
        userdata["temp_threshold"] = new_temp_threshold
    
    print("Valid Message")
    return

def subscriber(client, broker, port):
    client.on_connect = on_connect
    client.on_message = on_message
    return




def main():

    lock = threading.Lock()

    BROKER = "broker.emqx.io"
    PORT = 1883

    dht_device = adafruit_dht.DHT11(D4, use_pulseio=True)

    mac_hex = f"{uuid.getnode():012x}"
    mac_address = ":".join(mac_hex[i : i + 2] for i in range(0, 12, 2))
   
    publisher_topic =  "ecai27/group8/telemetry"
    subscriber_topic = f"ecai27/group8/config/{mac_address}"

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

    config = {
        "server_url": "https://e584b0e3-c476-4447-b234-29cccdd31031.deepnoteproject.com:443",
        "mac_address": mac_address,
        "config_subscriber_topic": subscriber_topic,
        "lock": lock,
        "config_ready": threading.Event()
    }

    client.user_data_set(config)

    subscriber(client, BROKER, PORT)
    client.connect(BROKER, PORT)
    client.loop_start()


    try:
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
                        "temp_threshold": temp_threshold
                    }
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
    


main()