import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

def test_data_fetch():
    # Test with a reliable ticker like RELIANCE.NS
    ticker = "RELIANCE.NS"
    
    # 32 months from now
    start_date = datetime.now() - timedelta(days=32*30)
    
    print(f"Testing data fetch for {ticker}")
    print(f"Start date: {start_date}")
    print(f"Current date: {datetime.now()}")
    print("-" * 50)
    
    try:
        # Try monthly data
        print("Fetching monthly data...")
        df_monthly = yf.download(ticker, start=start_date, interval="1mo", auto_adjust=True, progress=False)
        
        print(f"Monthly data shape: {df_monthly.shape}")
        print(f"Monthly data columns: {df_monthly.columns.tolist()}")
        print(f"Monthly data column type: {type(df_monthly.columns)}")
        
        if isinstance(df_monthly.columns, pd.MultiIndex):
            print("MultiIndex detected, flattening...")
            df_monthly.columns = df_monthly.columns.get_level_values(0)
            print(f"After flattening: {df_monthly.columns.tolist()}")
        
        print(f"Monthly data first 5 rows:")
        print(df_monthly.head())
        print(f"Monthly data last 5 rows:")
        print(df_monthly.tail())
        
        if not df_monthly.empty:
            print(f"✅ Monthly data successful: {len(df_monthly)} rows")
        else:
            print("❌ Monthly data is empty")
            
    except Exception as e:
        print(f"❌ Error fetching monthly data: {e}")
    
    print("\n" + "="*50 + "\n")
    
    try:
        # Try daily data for comparison
        print("Fetching daily data...")
        df_daily = yf.download(ticker, start=start_date, interval="1d", auto_adjust=True, progress=False)
        
        print(f"Daily data shape: {df_daily.shape}")
        print(f"Daily data columns: {df_daily.columns.tolist()}")
        print(f"Daily data column type: {type(df_daily.columns)}")
        
        if isinstance(df_daily.columns, pd.MultiIndex):
            print("MultiIndex detected, flattening...")
            df_daily.columns = df_daily.columns.get_level_values(0)
            print(f"After flattening: {df_daily.columns.tolist()}")
        
        if not df_daily.empty:
            print(f"✅ Daily data successful: {len(df_daily)} rows")
            print(f"Daily data date range: {df_daily.index[0]} to {df_daily.index[-1]}")
        else:
            print("❌ Daily data is empty")
            
    except Exception as e:
        print(f"❌ Error fetching daily data: {e}")

if __name__ == "__main__":
    test_data_fetch()
