import json
import adafruit_dht
import uuid
import time
from board import D4


BROKER = "broker.emqx.io"
PORT = 1883

dht_device = adafruit_dht.DHT11(D4)
mac = uuid.getnode()
mac_address = ":".join(f"{(mac >> i) & 0xFF:02x}" for i in range(40, -1, -8))

def main():
    sampling_interval = 5
    temp_threshold = 25.0

    while True:
        temperature = dht_device.temperature
        humidity = dht_device.humidity
        timestamp_ms = int(time.time() * 1000)

        print(temperature, "\t", humidity)
        time.sleep(sampling_interval)
