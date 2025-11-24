import paho.mqtt.client as mqtt

# Callback for receiving message
def on_message(client, userdata, msg):
    print(f"📥 Received from {msg.topic}: {msg.payload.decode()}")

# Create client and assign callback
client = mqtt.Client()
client.on_message = on_message

# Connect to broker
client.connect("test.mosquitto.org", 1883, 60)

# Subscribe to the topic
client.subscribe("intern/sensordata")

# Keep the client loop running
client.loop_forever()
