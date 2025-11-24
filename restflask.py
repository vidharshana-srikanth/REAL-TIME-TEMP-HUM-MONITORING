import random
import time
import pandas as pd
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import threading
from flask import Flask, jsonify

# Shared DataFrame (in memory)
df = pd.DataFrame(columns=["Timestamp", "Temperature", "Humidity"])

# Function to simulate data generation
def generate_data():
    global df
    while True:
        temperature = random.uniform(20, 40)
        humidity = random.uniform(30, 80)
        timestamp = datetime.now()

        print(f"Temperature: {temperature:.2f} °C, Humidity: {humidity:.2f} %")

        if temperature > 30:
            print("⚠️ High temperature detected!")

        if humidity > 70:
            print("⚠️ High humidity detected!")

        print("-" * 40)

        # Append to the DataFrame
        new_row = pd.DataFrame([[timestamp, temperature, humidity]], columns=df.columns)
        df = pd.concat([df, new_row], ignore_index=True)
        df.to_csv("live_dataA.csv", index=False)

        time.sleep(1)

# Start data generation in a separate thread
generator_thread = threading.Thread(target=generate_data, daemon=True)
generator_thread.start()

# Flask app setup
app = Flask(__name__)

@app.route("/latest-readings", methods=["GET"])
def latest_readings():
    global df
    if df.empty:
        return jsonify([])

    last_10 = df.tail(10).copy()
    last_10["Timestamp"] = last_10["Timestamp"].astype(str)
    return jsonify(last_10.to_dict(orient="records"))

# Start Flask in a separate thread
def run_flask():
    app.run(port=5000, debug=False, use_reloader=False)

flask_thread = threading.Thread(target=run_flask, daemon=True)
flask_thread.start()

# Setup plot
fig, ax = plt.subplots()
line_temp, = ax.plot([], [], 'r-', label='Temperature (°C)')
line_hum, = ax.plot([], [], 'b-', label='Humidity (%)')

def init():
    ax.set_xlabel('Timestamp')
    ax.set_ylabel('Value')
    ax.set_title('Live Temperature and Humidity Plot')
    ax.legend()
    return line_temp, line_hum

def update(frame):
    if df.empty:
        return line_temp, line_hum

    df_copy = df.copy()
    df_copy['Timestamp'] = pd.to_datetime(df_copy['Timestamp'])

    x = df_copy['Timestamp']
    y_temp = df_copy['Temperature']
    y_hum = df_copy['Humidity']

    line_temp.set_data(x, y_temp)
    line_hum.set_data(x, y_hum)

    ax.relim()
    ax.autoscale_view()
    fig.autofmt_xdate()

    return line_temp, line_hum

ani = animation.FuncAnimation(fig, update, init_func=init, interval=1000, blit=False)

# Show the live plot
plt.show()
#http://localhost:5000/latest-readings    -> for output in webserver