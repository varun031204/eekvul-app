import yfinance as yf
from datetime import datetime, timedelta

def test_data_availability():
    """Test what data is actually available from Yahoo Finance for NSE stocks"""
    
    ticker = 'RELIANCE.NS'
    print(f"Testing data availability for {ticker}")
    
    try:
        stock = yf.Ticker(ticker)
        
        # Test monthly data with max period
        monthly_data = stock.history(period='max', interval='1mo')
        print(f"Monthly data available: {len(monthly_data)} months")
        
        if not monthly_data.empty:
            print(f"Date range: {monthly_data.index[0]} to {monthly_data.index[-1]}")
            print(f"Last 5 months:")
            print(monthly_data.tail(5)[['Open', 'High', 'Low', 'Close']])
            
            # Check if we can calculate indicators
            if len(monthly_data) >= 20:
                monthly_data['SMA20'] = monthly_data['Close'].rolling(20).mean()
                monthly_data['BB_std'] = monthly_data['Close'].rolling(20).std()
                monthly_data['UpperBB20'] = monthly_data['SMA20'] + (2 * monthly_data['BB_std'])
                
                clean_data = monthly_data.dropna()
                print(f"Clean data after indicators: {len(clean_data)} months")
                
                if len(clean_data) >= 12:
                    print("✅ Sufficient data for 12-month analysis")
                    last_12 = clean_data.tail(12)
                    print(f"Analysis data range: {last_12.index[0]} to {last_12.index[-1]}")
                else:
                    print("❌ Insufficient clean data for analysis")
            else:
                print("❌ Not enough data for 20-period indicators")
        else:
            print("❌ No monthly data available")
            
        # Also test daily data
        daily_data = stock.history(period='2y', interval='1d')
        print(f"\nDaily data available: {len(daily_data)} days")
        
        return monthly_data, daily_data
        
    except Exception as e:
        print(f"Error testing data: {e}")
        return None, None

if __name__ == "__main__":
    test_data_availability()
