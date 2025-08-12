from utils.data_fetch import fetch_ohlcv
from utils.indicators import compute_sma, compute_bbands

if __name__ == '__main__':
    df = fetch_ohlcv('^NSEI', '2020-01-01', '1mo')
    print("Raw data:", df.head())
    upper, lower = compute_bbands(df['Close'])
    print("Upper BB:", upper.dropna().head())

