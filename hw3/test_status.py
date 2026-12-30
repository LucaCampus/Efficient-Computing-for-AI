import requests


class Client:

    def __init__(self, host, port):
        self.base_url = f"http://{host}:{port}"

    def get_status(self):
        response = requests.get(
            f"{self.base_url}/status",
            timeout=5
        )

        return response.json()


if __name__ == "__main__":
    client = Client("https://e584b0e3-c476-4447-b234-29cccdd31031.deepnoteproject.com/", 8080)
    print(client.get_status())