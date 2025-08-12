import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

def test_daily_data():
    ticker = "RELIANCE.NS"
    
    # Test 12 months of daily data
    start_date = datetime.now() - timedelta(days=12*30)
    
    print(f"Testing daily data for {ticker}")
    print(f"Start date: {start_date.strftime('%Y-%m-%d')}")
    print(f"Current date: {datetime.now().strftime('%Y-%m-%d')}")
    
    try:
        df = yf.download(ticker, start=start_date, interval="1d", auto_adjust=True, progress=False)
        
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        print(f"Daily data rows: {len(df)}")
        
        if not df.empty:
            print(f"Date range: {df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}")
            print(f"✅ Success: {len(df)} daily data points")
            
            # Calculate approximate months of data
            days_span = (df.index[-1] - df.index[0]).days
            months_span = days_span / 30
            print(f"📅 Approximate months of data: {months_span:.1f}")
            
            # Show sample of data
            print("\nSample data:")
            print(df.head(3))
            
        else:
            print("❌ No data returned")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_daily_data()
