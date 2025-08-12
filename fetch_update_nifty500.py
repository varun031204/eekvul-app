import requests
import pandas as pd
import io
from utils.tickers import save_tickers

def fetch_nifty500_tickers():
    url = "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv"
    headers = {
        "User-Agent": "Mozilla/5.0",
    }
    response = requests.get(url, headers=headers, timeout=10)
    if response.status_code != 200:
        raise Exception(f"Failed to fetch Nifty 500 list. Status code: {response.status_code}")
    df = pd.read_csv(io.StringIO(response.text))
    tickers = [symbol + ".NS" for symbol in df['Symbol']]
    return tickers

if __name__ == "__main__":
    tickers = fetch_nifty500_tickers()
    path = save_tickers(tickers)
    print(f"Saved Nifty 500 list to {path}")
