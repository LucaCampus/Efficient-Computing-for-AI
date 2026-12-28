import json

import adafruit_dht
import time
import traceback
from board import D4

import paho.mqtt.client as mqtt

import uuid



BROKER = "broker.emqx.io"
PORT = 1883
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.connect(BROKER, PORT)
client.loop_start()

def publisher():
    dht_device = adafruit_dht.DHT11(D4, use_pulseio=True)

    mac_hex = f"{uuid.getnode():012x}"
    mac_address = ":".join(mac_hex[i : i + 2] for i in range(0, 12, 2))


    topic = "ecai27/group8/telemetry"
    
    sampling_interval = 5
    temp_threshold = 25.0

    try:
        while True:
            try:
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

            except Exception as e:
                print("[ERROR]", repr(e), flush=True)
                traceback.print_exc()

            time.sleep(5)

    except KeyboardInterrupt:
        print("\n[DEBUG] Program interrupted")

    finally:
        dht_device.exit()



def subscriber():
    