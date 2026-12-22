"""Check temperature and humidity from the DHT11 on GPIO 4."""

import time


def main():
    import adafruit_dht
    from board import D4

    sensor = adafruit_dht.DHT11(D4)
    try:
        for attempt in range(1, 6):
            try:
                temperature = sensor.temperature
                humidity = sensor.humidity
                if temperature is not None and humidity is not None:
                    print(f"Temperature: {temperature} °C | Humidity: {humidity} %RH")
                    return
                print(f"Attempt {attempt}: incomplete reading")
            except RuntimeError as error:
                print(f"Attempt {attempt}: {error}")
            if attempt < 5:
                time.sleep(2)
    finally:
        sensor.exit()
    raise SystemExit("No valid DHT11 reading after 5 attempts.")


if __name__ == "__main__":
    main()
