import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

def fetch_ohlcv(ticker, start, interval):
    """
    Download OHLCV for `ticker` from `start` date to today.
    """
    try:
        df = yf.download(ticker,
                         start=start,
                         interval=interval,
                         auto_adjust=True,
                         progress=False)
        
        # Handle MultiIndex columns from yfinance
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        return df
    except Exception as e:
        print(f"Error fetching data for {ticker}: {e}")
        return None

def fetch_monthly_ohlcv(ticker, months=32):
    """
    Fetch monthly OHLCV data for the specified number of months.
    
    Args:
        ticker: Stock symbol with .NS suffix
        months: Number of months of historical data to fetch (default 32)
    
    Returns:
        DataFrame with monthly OHLC data
    """
    try:
        stock = yf.Ticker(ticker)
        
        # Use period parameter instead of start date for better results
        # Yahoo Finance periods: 1d,5d,1mo,3mo,6mo,1y,2y,5y,10y,ytd,max
        if months <= 1:
            period = "1mo"
        elif months <= 3:
            period = "3mo"
        elif months <= 6:
            period = "6mo"
        elif months <= 12:
            period = "1y"
        elif months <= 24:
            period = "2y"
        elif months <= 60:
            period = "5y"
        else:
            period = "max"
        
        # Fetch monthly data using period
        df = stock.history(period=period, interval='1mo')
        
        if df.empty:
            print(f"No monthly data available for {ticker}")
            return None
            
        # Handle MultiIndex columns from yfinance
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
            
        # Ensure we have the required columns
        required_columns = ['Open', 'High', 'Low', 'Close', 'Volume']
        if not all(col in df.columns for col in required_columns):
            print(f"Missing required columns for {ticker}")
            return None
        
        # Return the most recent 'months' of data if we have more than requested
        if len(df) > months:
            df = df.tail(months)
            
        return df[required_columns]
        
    except Exception as e:
        print(f"Error fetching monthly data for {ticker}: {e}")
        return None
