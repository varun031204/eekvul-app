from utils.data_fetch import fetch_monthly_ohlcv
from utils.analysis_monthly import analyze_monthly

def test_analysis():
    """Test the monthly analysis function"""
    
    ticker = 'RELIANCE.NS'
    print(f"Testing analysis for {ticker}")
    
    # Fetch monthly data
    df = fetch_monthly_ohlcv(ticker, months=32)
    
    if df is None:
        print("❌ No data returned from fetch_monthly_ohlcv")
        return
    
    print(f"✅ Fetched {len(df)} months of data")
    print(f"Date range: {df.index[0]} to {df.index[-1]}")
    print(f"Columns: {df.columns.tolist()}")
    print(f"Sample data:")
    print(df.tail(3))
    
    # Run analysis
    print("\nRunning analysis...")
    result = analyze_monthly(df, ticker)
    
    print(f"Analysis result:")
    for key, value in result.items():
        if key not in ['last_6_months', 'months_7_to_12']:
            print(f"  {key}: {value}")
    
    if 'last_6_months' in result:
        print(f"\nCondition 1 data points: {len(result['last_6_months'])}")
    
    if 'months_7_to_12' in result:
        print(f"Condition 2 data points: {len(result['months_7_to_12'])}")

if __name__ == "__main__":
    test_analysis()
