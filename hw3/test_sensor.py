import adafruit_dht
from board import D4

dht = adafruit_dht.DHT11(D4, use_pulseio=False)

try:
    print(dht.temperature, dht.humidity)
except RuntimeError as e:
    print(e)
finally:
    dht.exit()