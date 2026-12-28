import adafruit_dht
import time
from board import D4

while True:
    dht_device = adafruit_dht.DHT11(D4, use_pulseio=False)

    try:
        temperature = dht_device.temperature
        humidity = dht_device.humidity

        print(f"Temperature: {temperature}")
        print(f"Humidity: {humidity}")

    except RuntimeError as e:
        print(f"ERROR: {e}")

    finally:
        dht_device.exit()

    time.sleep(5)