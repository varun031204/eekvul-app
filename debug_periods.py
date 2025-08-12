import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

def test_different_periods():
    ticker = "RELIANCE.NS"
    
    periods = [
        ("12 months", 12),
        ("18 months", 18), 
        ("24 months", 24),
        ("32 months", 32)
    ]
    
    for period_name, months in periods:
        print(f"\n=== Testing {period_name} ===")
        start_date = datetime.now() - timedelta(days=months*30)
        
        try:
            df = yf.download(ticker, start=start_date, interval="1mo", auto_adjust=True, progress=False)
            
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            print(f"Start date: {start_date.strftime('%Y-%m-%d')}")
            print(f"Data rows: {len(df)}")
            
            if not df.empty:
                print(f"Date range: {df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}")
                print(f"✅ Success: {len(df)} monthly data points")
            else:
                print("❌ No data returned")
                
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_different_periods()
