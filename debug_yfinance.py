#!/usr/bin/env python3
"""
Debug script to test yfinance data fetching for Indian stocks
"""
import yfinance as yf
import pandas as pd
from datetime import datetime
from dateutil.relativedelta import relativedelta

def test_single_ticker(ticker, months_back=18):
    """Test data fetching for a single ticker"""
    print(f"\n🔍 Testing {ticker}...")
    
    # Calculate start date
    start_date = datetime.now() - relativedelta(months=months_back)
    start_str = start_date.strftime("%Y-%m-%d")
    end_str = datetime.now().strftime("%Y-%m-%d")
    
    print(f"📅 Date range: {start_str} to {end_str} ({months_back} months)")
    
    # Test monthly data
    print("\n📊 Testing monthly data...")
    try:
        monthly_df = yf.download(ticker, start=start_str, end=end_str, interval="1mo", auto_adjust=True, progress=False)
        if not monthly_df.empty:
            print(f"✅ Monthly data: {len(monthly_df)} rows")
            print(f"📈 Date range: {monthly_df.index[0]} to {monthly_df.index[-1]}")
            print(f"🏷️  Columns: {list(monthly_df.columns)}")
            print(f"📋 Last 3 rows:")
            print(monthly_df.tail(3))
        else:
            print("❌ No monthly data available")
    except Exception as e:
        print(f"❌ Monthly data error: {e}")
    
    # Test weekly data
    print("\n📊 Testing weekly data...")
    try:
        weekly_df = yf.download(ticker, start=start_str, end=end_str, interval="1wk", auto_adjust=True, progress=False)
        if not weekly_df.empty:
            print(f"✅ Weekly data: {len(weekly_df)} rows")
            print(f"📈 Date range: {weekly_df.index[0]} to {weekly_df.index[-1]}")
        else:
            print("❌ No weekly data available")
    except Exception as e:
        print(f"❌ Weekly data error: {e}")
    
    # Test daily data (last 30 days only)
    print("\n📊 Testing daily data (last 30 days)...")
    try:
        daily_start = datetime.now() - relativedelta(days=30)
        daily_df = yf.download(ticker, start=daily_start.strftime("%Y-%m-%d"), end=end_str, interval="1d", auto_adjust=True, progress=False)
        if not daily_df.empty:
            print(f"✅ Daily data: {len(daily_df)} rows")
            print(f"📈 Date range: {daily_df.index[0]} to {daily_df.index[-1]}")
        else:
            print("❌ No daily data available")
    except Exception as e:
        print(f"❌ Daily data error: {e}")

if __name__ == "__main__":
    # Test well-known Indian stocks
    test_tickers = [
        "RELIANCE.NS",
        "BHARTIARTL.NS", 
        "TCS.NS",
        "INFY.NS",
        "HINDUNILVR.NS"
    ]
    
    print("🚀 Testing yfinance data fetching for Indian stocks...")
    print(f"📅 Current date: {datetime.now().strftime('%Y-%m-%d')}")
    
    for ticker in test_tickers:
        test_single_ticker(ticker)
        print("\n" + "="*50)
    
    print("\n🎯 Test completed!")
