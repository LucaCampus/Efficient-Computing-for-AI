import requests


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


if __name__ == "__main__":
    client = Client(
        "e584b0e3-c476-4447-b234-29cccdd31031.deepnoteproject.com",
        443
    )

    print(client.get_status())