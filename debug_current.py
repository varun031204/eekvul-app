import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

def test_current_data():
    ticker = "360ONE.NS"  # Same ticker from working scan
    
    # Try different approaches
    approaches = [
        ("No start date", None),
        ("Start from 2024-01-01", "2024-01-01"),
        ("Start from 2023-01-01", "2023-01-01"),
        ("Start from 6 months ago", datetime.now() - timedelta(days=180))
    ]
    
    for approach_name, start_param in approaches:
        print(f"\n=== {approach_name} ===")
        try:
            if start_param is None:
                # Get maximum available data
                df = yf.download(ticker, interval="1d", auto_adjust=True, progress=False)
            else:
                df = yf.download(ticker, start=start_param, interval="1d", auto_adjust=True, progress=False)
            
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            if not df.empty:
                print(f"✅ Got {len(df)} rows")
                print(f"📅 Date range: {df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}")
                
                # Calculate months
                days_span = (df.index[-1] - df.index[0]).days
                months_span = days_span / 30
                print(f"📊 Approximate months: {months_span:.1f}")
                
                # Check if we have enough for 12-month analysis
                if len(df) >= 250:  # ~250 trading days in a year
                    print("✅ Sufficient for 12-month analysis")
                else:
                    print("❌ Insufficient for 12-month analysis")
                    
            else:
                print("❌ No data")
                
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_current_data()
