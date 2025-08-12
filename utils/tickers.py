import os
import json
import datetime
import requests
import pandas as pd
import io

DATA_DIR = "data"

# Ensure data directory exists
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)


def get_latest_tickers_file():
    """Get the latest JSON ticker file."""
    files = sorted(
        [f for f in os.listdir(DATA_DIR) if f.startswith("nifty500_tickers_")],
        reverse=True,
    )
    return os.path.join(DATA_DIR, files[0]) if files else None


def load_tickers():
    """Load tickers from latest JSON file."""
    file = get_latest_tickers_file()
    if file:
        with open(file, "r") as f:
            data = json.load(f)
            return data.get("tickers", [])
    return []


def get_ticker_metadata():
    """Get metadata about the latest ticker file including last updated time."""
    file = get_latest_tickers_file()
    if file:
        try:
            with open(file, "r") as f:
                data = json.load(f)
                return {
                    "last_updated": data.get("last_updated", "Unknown"),
                    "last_updated_time": data.get("last_updated_time", "Unknown"),
                    "refresh_count": data.get("refresh_count", 0),
                    "ticker_count": len(data.get("tickers", [])),
                    "file_name": os.path.basename(file)
                }
        except Exception as e:
            print(f"Error reading ticker metadata: {e}")
    
    return {
        "last_updated": "No data",
        "last_updated_time": "No data",
        "refresh_count": 0,
        "ticker_count": 0,
        "file_name": "None"
    }


def refresh_tickers():
    """Fetch and save latest Nifty 500 tickers with timestamp."""
    print("📥 Fetching latest Nifty 500 tickers...")
    url = "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv"
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers, timeout=10)
    if response.status_code != 200:
        raise Exception(f"Failed to fetch tickers: {response.status_code}")

    df = pd.read_csv(io.StringIO(response.text))
    tickers = [symbol.strip() + ".NS" for symbol in df["Symbol"]]
    
    now = datetime.datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    timestamp_str = now.strftime("%Y-%m-%d %H:%M:%S")
    
    file_name = f"nifty500_tickers_{today_str}.json"
    path = os.path.join(DATA_DIR, file_name)
    
    # Check if file exists to increment refresh count
    refresh_count = 1
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                existing_data = json.load(f)
                refresh_count = existing_data.get("refresh_count", 0) + 1
        except:
            refresh_count = 1
    
    with open(path, "w") as f:
        json.dump({
            "last_updated": today_str,
            "last_updated_time": timestamp_str,
            "refresh_count": refresh_count,
            "tickers": tickers
        }, f, indent=4)
    
    print(f"✅ Saved {len(tickers)} tickers to {file_name} at {timestamp_str} (Refresh #{refresh_count})")
    return path


def save_tickers(tickers):
    """Save tickers list to a JSON file with today's date and time."""
    now = datetime.datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    timestamp_str = now.strftime("%Y-%m-%d %H:%M:%S")
    
    file_name = f"nifty500_tickers_{today_str}.json"
    path = os.path.join(DATA_DIR, file_name)
    
    with open(path, "w") as f:
        json.dump({
            "last_updated": today_str,
            "last_updated_time": timestamp_str,
            "refresh_count": 1,
            "tickers": tickers
        }, f, indent=4)
    
    print(f"✅ Saved {len(tickers)} tickers to {file_name} at {timestamp_str}")
    return path
    return tickers
