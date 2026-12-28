from datetime import datetime
import time
import paho.mqtt.client as mqtt

BROKER = "broker.emqx.io"
PORT = 1883
STUDENT_ID = "s364215"  # Replace with your student ID

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.connect(BROKER, PORT)
client.loop_start()

try:
    for i in range(0, 6):
        if(i%2 == 0):
            t1 = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
            
            topic = f"{STUDENT_ID}/timestamp"
            payload = f"{t1}"
            client.publish(topic, payload)
            print(f"Published '{payload}' to '{topic}'")
        
        t2 = time.time()
        topic = f"{STUDENT_ID}/timestamp"
        payload = f"{t2}"
        client.publish(topic, payload)
        print(f"Published '{payload}' to '{topic}'")
        time.sleep(5)
finally:
    client.loop_stop()
    client.disconnect()