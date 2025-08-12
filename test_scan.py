#!/usr/bin/env python3
"""Quick test script for the scan functionality"""

from app import run_scan

def test_small_scan():
    """Test scan with a small set of tickers"""
    print("🔍 Testing small scan...")
    test_tickers = ['ACC.NS', 'AIAENG.NS']
    
    try:
        results = run_scan(test_tickers)
        print(f"✅ Scan completed! Processed {len(results)} tickers")
        
        for ticker, result in results.items():
            status = result.get("status", "Unknown")
            print(f"📈 {ticker}: {status}")
            
        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    test_small_scan()
