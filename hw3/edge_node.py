import adafruit_dht
import time
import traceback
from board import D4

print("[DEBUG] Initializing sensor", flush=True)

dht_device = adafruit_dht.DHTBase(
    True, D4, 18000, True, max_pulses=150
)

print("[DEBUG] Sensor object created", flush=True)

try:
    while True:
        try:
            print("[DEBUG] Reading temperature", flush=True)
            temperature = dht_device.temperature
            print("[DEBUG] Temperature:", temperature, flush=True)

            print("[DEBUG] Reading humidity", flush=True)
            humidity = dht_device.humidity
            print("[DEBUG] Humidity:", humidity, flush=True)

        except Exception as e:
            print("[ERROR]", repr(e), flush=True)
            traceback.print_exc()

        time.sleep(5)

except KeyboardInterrupt:
    print("[DEBUG] Program interrupted")

finally:
    print("[DEBUG] Releasing sensor")
    dht_device.exit()