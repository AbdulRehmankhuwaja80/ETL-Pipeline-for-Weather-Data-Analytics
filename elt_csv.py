import requests
import pandas as pd
import os
import json
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
API_KEY = os.getenv("API_KEY")

cities = [
    "Lahore", "Karachi", "Islamabad",
    "New York", "London", "Tokyo",
    "Dubai", "Paris", "Sydney",
    "Toronto", "Berlin", "Mumbai"
]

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
                print(f"Failed to fetch data for {city}")
        except Exception as e:
            print(f"Error fetching {city}: {e}")

    return results

# ----------------------
# TRANSFORM
# ----------------------
def transform(data):
    records = []

    for item in data:
        try:
            records.append({
                "city": item["name"],
                "temperature_c": round(item["main"]["temp"] - 273.15, 2),
                "humidity": item["main"]["humidity"],
                "wind_speed": item["wind"]["speed"],
                "recorded_at": datetime.utcnow()
            })
        except KeyError:
            continue

    return pd.DataFrame(records)

# ----------------------
# SAVE TO CSV
# ----------------------
def save_csv(df, filename="weather_data.csv"):
    df.to_csv(filename, index=False)
    print(f"Data saved to {filename}")

# ----------------------
# MAIN
# ----------------------
if __name__ == "__main__":
    print("Extracting weather data...")

    raw_data = extract()

    if raw_data:
        df = transform(raw_data)

        if not df.empty:
            save_csv(df)
        else:
            print("No data to save.")
    else:
        print("No data extracted.")