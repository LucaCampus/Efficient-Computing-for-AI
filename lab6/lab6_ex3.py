import requests
import argparse
import math

url = "https://api.open-meteo.com/v1/forecast"


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--lat", type=float)
    parser.add_argument("--lon", type=float)
    args = parser.parse_args()

    lat = args.lat
    lon = args.lon
    query_params = {
        "latitude": lat,
        "longitude": lon,
        "current_weather": "true",
        "daily": "temperature_2m_max,temperature_2m_min",
        "timezone": "auto"
    }

    response = requests.get(url, params=query_params)

    if response.status_code == 200:
        data = response.json()  # Automatically parses JSON response into a dict
        temp = data["current_weather"]["temperature"]
        wind = data["current_weather"]["windspeed"]
        minimum = data["daily"]["temperature_2m_min"][0]
        maximum = data["daily"]["temperature_2m_max"][0]
        print(f"Location: ({lat}, {lon})")
        print(f"Current temperature: {temp} °C (Wind: {wind}km/h)")
        print(f"Today's Min/Max Temp: {minimum} °C/{maximum} °C")
    else:
        print(f"Request failed with status {response.status_code}: {response.text}")

main()