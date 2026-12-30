import requests
import uuid
import json


class Client:

    def __init__(self, host, port):
        self.base_url = f"https://{host}:{port}"

    def get_status(self):
        response = requests.get(
            f"{self.base_url}/status",
            timeout=5
        )

        response.raise_for_status()
        return response.json()

    
    def get_stats(self, mac_address, limit=10):
        response = requests.get(
            f"{self.base_url}/stats/{mac_address}",
	    params = {"limit" : limit}
        )

        response.raise_for_status()
        return response.json()

    def get_alerts(self, mac_address, limit=10):
        response = requests.get(
                    f"{self.base_url}/alerts/{mac_address}",
                params = {"limit" : limit}
                )
        response.raise_for_status()
        return response.json()

    def put_config(self, mac_address, body):
        response = requests.get(
                    f"{self.base_url}/config/{mac_address}",
                params = {"body" : body}
                )
        response.raise_for_status()
        return response.json()


if __name__ == "__main__":
    client = Client(
        "e584b0e3-c476-4447-b234-29cccdd31031.deepnoteproject.com",
        443
    )
    mac_hex = f"{uuid.getnode():012x}"
    mac_address = ":".join(mac_hex[i : i + 2] for i in range(0, 12, 2))

    body = {
        'sampling_interval' : 10,
        'temp_threshold' : 20
    }
    
    print(client.put_config(mac_address=mac_address, body=body))
