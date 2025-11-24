import random
import time
import pandas as pd
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import matplotlib.dates as mdates
import threading
from flask import Flask, jsonify
import paho.mqtt.client as mqtt
import json
import sqlite3
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# In-memory DataFrame
df = pd.DataFrame(columns=["Timestamp", "Temperature", "Humidity"])

# Path to DB
db_path = r"D:\\internship\\REALTIMEDATAPROJECT\\sensor_dataC.db"
print(f"📁 Database will be saved at: {db_path}")

# SQLite connection
conn = sqlite3.connect(db_path, check_same_thread=False)
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT,
    temperature REAL,
    humidity REAL
)
""")
conn.commit()

# Control flag for GUI start/stop
generate_flag = {"run": True}

def generate_data():
    global df
    while True:
        if generate_flag["run"]:
            temperature = round(random.uniform(20.0, 40.0), 2)
            humidity = round(random.uniform(30.0, 80.0), 2)
            timestamp = datetime.now()

            print(f"Temperature: {temperature} °C, Humidity: {humidity} %")
            if temperature > 30:
                print("⚠️ High temperature detected!")
            if humidity > 70:
                print("⚠️ High humidity detected!")
            print("-" * 40)

            cursor.execute("INSERT INTO readings (timestamp, temperature, humidity) VALUES (?, ?, ?)",
                           (str(timestamp), temperature, humidity))
            conn.commit()

            new_row = pd.DataFrame([[timestamp, temperature, humidity]], columns=df.columns)
            df = pd.concat([df, new_row], ignore_index=True)
        time.sleep(1)

threading.Thread(target=generate_data, daemon=True).start()

def publish_to_mqtt():
    mqtt_client = mqtt.Client()
    try:
        mqtt_client.connect("test.mosquitto.org", 1883, 60)
    except Exception as e:
        print(f"❌ MQTT connection failed: {e}")
        return

    while True:
        if not df.empty:
            latest = df.iloc[-1]
            payload = {
                "temperature": latest["Temperature"],
                "humidity": latest["Humidity"],
                "timestamp": str(latest["Timestamp"])
            }
            mqtt_client.publish("intern/sensordata", json.dumps(payload))
            print(f"📱 MQTT Published: {payload}")
        time.sleep(5)

threading.Thread(target=publish_to_mqtt, daemon=True).start()

# Flask
app = Flask(__name__)
@app.route("/latest-readings", methods=["GET"])
def latest_readings():
    cursor.execute("SELECT timestamp, temperature, humidity FROM readings ORDER BY id DESC LIMIT 10")
    rows = cursor.fetchall()
    return jsonify([
        {"Timestamp": row[0], "Temperature": row[1], "Humidity": row[2]} for row in reversed(rows)
    ])

def run_flask():
    app.run(port=5000, debug=False, use_reloader=False)

threading.Thread(target=run_flask, daemon=True).start()

# Tkinter GUI with embedded Matplotlib

def start_tkinter_dashboard():
    def update_labels():
        if not df.empty:
            latest = df.iloc[-1]
            temp = latest['Temperature']
            hum = latest['Humidity']
            timestamp = latest['Timestamp']

            temp_label_var.set(f"{temp:.2f} °C")
            hum_label_var.set(f"{hum:.2f} %")
            time_label_var.set(f"{timestamp}")

            if temp > 30:
                temp_value_label.config(background="red", foreground="white")
            else:
                temp_value_label.config(background="white", foreground="black")

            if hum > 70:
                hum_value_label.config(background="blue", foreground="white")
            else:
                hum_value_label.config(background="white", foreground="black")

        root.after(1000, update_labels)

    def start():
        generate_flag["run"] = True
        status_label.config(text="✅ Status: Running", foreground="green")

    def stop():
        generate_flag["run"] = False
        status_label.config(text="⏸️ Status: Paused", foreground="orange")

    def export_to_csv():
        file_path = filedialog.asksaveasfilename(defaultextension=".csv",
                                                 filetypes=[("CSV files", "*.csv")])
        if file_path:
            try:
                df.to_csv(file_path, index=False)
                messagebox.showinfo("Export Successful", f"Data exported to:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Export Failed", f"Error: {str(e)}")

    root = tk.Tk()
    root.title("🌡️ Real-Time Sensor Dashboard")
    root.geometry("800x600")

    ttk.Label(root, text="Real-Time Temperature & Humidity", font=("Arial", 16, "bold")).pack(pady=10)

    info_frame = ttk.Frame(root)
    info_frame.pack(pady=10)

    ttk.Label(info_frame, text="Temperature:", font=("Arial", 12)).grid(row=0, column=0, padx=5, pady=5)
    temp_label_var = tk.StringVar()
    temp_value_label = ttk.Label(info_frame, textvariable=temp_label_var, font=("Arial", 14))
    temp_value_label.grid(row=0, column=1, padx=5, pady=5)

    ttk.Label(info_frame, text="Humidity:", font=("Arial", 12)).grid(row=1, column=0, padx=5, pady=5)
    hum_label_var = tk.StringVar()
    hum_value_label = ttk.Label(info_frame, textvariable=hum_label_var, font=("Arial", 14))
    hum_value_label.grid(row=1, column=1, padx=5, pady=5)

    time_label_var = tk.StringVar()
    ttk.Label(info_frame, textvariable=time_label_var, font=("Arial", 10, "italic")).grid(row=2, column=0, columnspan=2, pady=5)

    button_frame = ttk.Frame(root)
    button_frame.pack(pady=10)
    ttk.Button(button_frame, text="▶️ Start", command=start).grid(row=0, column=0, padx=5)
    ttk.Button(button_frame, text="⏸️ Stop", command=stop).grid(row=0, column=1, padx=5)
    ttk.Button(button_frame, text="📤 Export to CSV", command=export_to_csv).grid(row=0, column=2, padx=5)

    status_label = ttk.Label(root, text="✅ Status: Running", font=("Arial", 10, "bold"), foreground="green")
    status_label.pack(pady=5)

    # Matplotlib Figure
    fig, ax = plt.subplots(figsize=(7, 3))
    line_temp, = ax.plot([], [], 'r-', label='Temperature (°C)')
    line_hum, = ax.plot([], [], 'b-', label='Humidity (%)')
    ax.set_xlabel('Timestamp')
    ax.set_ylabel('Value')
    ax.set_title('Live Temperature and Humidity Plot')
    ax.legend()
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))

    canvas = FigureCanvasTkAgg(fig, master=root)
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def update_plot(frame):
        if df.empty:
            return
        df_copy = df.copy()
        df_copy["Timestamp"] = pd.to_datetime(df_copy["Timestamp"])
        x = df_copy["Timestamp"]
        y_temp = df_copy["Temperature"]
        y_hum = df_copy["Humidity"]

        line_temp.set_data(x, y_temp)
        line_hum.set_data(x, y_hum)
        ax.set_xlim(x.min(), x.max())
        ax.set_ylim(0, 100)
        ax.relim()
        ax.autoscale_view()
        fig.autofmt_xdate()
        canvas.draw()

    ani = animation.FuncAnimation(fig, update_plot, interval=1000)
    update_labels()
    root.mainloop()

start_tkinter_dashboard()
