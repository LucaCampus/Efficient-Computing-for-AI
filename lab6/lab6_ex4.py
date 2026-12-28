import requests

def get(url, topic, params={}):
    try:
        status = requests.get(url+"/"+topic, params)
        text = status.json()
        return (status, text)
    
    except requests.exceptions.ConnectionError:
        return "unreachable"

    except requests.exceptions.Timeout:
        return "timeout"

    except requests.exceptions.HTTPError:
        return "http_error"

def post(url, topic, payload):
    try:
        return requests.post(url+"/"+topic, json=payload)
    
    except requests.exceptions.ConnectionError:
        return "unreachable"

    except requests.exceptions.Timeout:
        return "timeout"

    except requests.exceptions.HTTPError:
        return "http_error"

def put(url, topic, payload):
    try:
        return requests.put(url+"/"+topic, json=payload)

    except requests.exceptions.ConnectionError:
        return "unreachable"

    except requests.exceptions.Timeout:
        return "timeout"

    except requests.exceptions.HTTPError:
        return "http_error"

def delete(url, topic):
    try:
        return requests.delete(url+"/"+topic)

    except requests.exceptions.ConnectionError:
        return "unreachable"

    except requests.exceptions.Timeout:
        return "timeout"

    except requests.exceptions.HTTPError:
        return "http_error"


def main():
    url = "https://e584b0e3-c476-4447-b234-29cccdd31031.deepnoteproject.com"
    status = get(url, "status")
    print(status)

    body = {
        "h_retention" : 86400000,
        "t_retention" : 172800000
    }

    # print(put(url, "sensor/e4:5f:01:d8:f5:4d", body))
    print(requests.get(url, "sensor/e4:5f:01:d8:f5:4d"))

    # payload = {
    #     "mac_address" : "e4:5f:01:d8:f5:4d"
    # }
    # post(url, "sensors", payload)

    # sensors = request(url, "sensors")
    # print (sensors)

    # params = {
    #     "min_t_samples" : 10
    # }
    # filtered_sensors = request(url, "sensors", params)
    # print(filtered_sensors)

  
    

main()