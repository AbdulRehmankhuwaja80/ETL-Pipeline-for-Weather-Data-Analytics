import requests
import pandas as pd
import psycopg2
import os
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("API_KEY")

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "dbname": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASS"),
    "port": os.getenv("DB_PORT")
}

cities = [
    "Lahore", "Karachi", "Islamabad",
    "New York", "London", "Tokyo",
    "Dubai", "Paris", "Sydney",
    "Toronto", "Berlin", "Mumbai"
]

# ----------------------
# DB CONNECTION
# ----------------------
def get_connection():
    return psycopg2.connect(**DB_CONFIG)

# ----------------------
# EXTRACT
# ----------------------
def extract():
    results = []

    for city in cities:
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}"
        
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                results.append(response.json())
            else:
                print(f"Failed: {city}")
        except Exception as e:
            print(f"Error fetching {city}: {e}")

    return results

# ----------------------
# LOAD RAW DATA
# ----------------------
def load_raw(data):
    conn = get_connection()
    cursor = conn.cursor()

    for item in data:
        try:
            cursor.execute(
                "INSERT INTO raw_weather (city, raw_json) VALUES (%s, %s)",
                (item.get("name"), json.dumps(item))
            )
        except Exception as e:
            print("Raw insert error:", e)

    conn.commit()
    cursor.close()
    conn.close()

# ----------------------
# TRANSFORM
# ----------------------
def transform(data):
    records = []

    for item in data:
        try:
            records.append({
                "city": item["name"],
                "temperature": item["main"]["temp"] - 273.15,
                "humidity": item["main"]["humidity"],
                "wind_speed": item["wind"]["speed"],
                "recorded_at": datetime.utcnow()
            })
        except KeyError:
            continue

    return pd.DataFrame(records)

# ----------------------
# LOAD CLEAN (UPSERT)
# ----------------------
def load_clean(df):
    conn = get_connection()
    cursor = conn.cursor()

    query = """
    INSERT INTO weather_data (city, temperature, humidity, wind_speed, recorded_at)
    VALUES (%s, %s, %s, %s, %s)
    ON CONFLICT (city, recorded_at)
    DO NOTHING;
    """

    for _, row in df.iterrows():
        cursor.execute(query, (
            row["city"],
            row["temperature"],
            row["humidity"],
            row["wind_speed"],
            row["recorded_at"]
        ))

    conn.commit()
    cursor.close()
    conn.close()

# ----------------------
# MAIN PIPELINE
# ----------------------
if __name__ == "__main__":
    print("Starting ETL pipeline...")

    raw_data = extract()

    if raw_data:
        load_raw(raw_data)

        df = transform(raw_data)

        if not df.empty:
            load_clean(df)
            print("Pipeline completed successfully!")
        else:
            print("No transformed data.")
    else:
        print("No data extracted.")