import pandas as pd
import numpy as np

def calculate_bollinger_bands(df, period=20, std_dev=2):
    """Calculate Bollinger Bands on monthly data"""
    df = df.copy()
    df['SMA20'] = df['Close'].rolling(window=period).mean()
    std = df['Close'].rolling(window=period).std()
    df['UpperBB20'] = df['SMA20'] + (std * std_dev)
    df['LowerBB20'] = df['SMA20'] - (std * std_dev)
    return df

def analyze_monthly(df, ticker):
    """
    Monthly analysis for OHLCV data per requirements:
    
    Requirements:
    - 32 months of data needed (20 months for indicators + 12 months for analysis)
    - Condition 1: Last 6 months - candle body between SMA20 and UpperBB20
    - Condition 2: Months 7-12 - consecutive growth + Upper BB touch
    
    Args:
        df: Monthly OHLCV DataFrame with 32 months of data
        ticker: Stock symbol
    """
    try:
        if df is None or df.empty:
            return {
                "is_candidate": False,
                "status": "No Data Available ❌",
                "bollinger_bands_signal": "No Signal",
                "data_quality": {
                    "total_months": 0,
                    "required_minimum": 32
                }
            }
        
        # Need at least 32 months (20 for indicators + 12 for analysis)
        if len(df) < 32:
            return {
                "is_candidate": False,
                "status": f"Insufficient Data ❌ (Need 32 months, got {len(df)})",
                "bollinger_bands_signal": "No Signal",
                "data_quality": {
                    "total_months": len(df),
                    "required_minimum": 32
                }
            }
        
        # Calculate 20-period indicators on monthly data
        df_with_indicators = calculate_bollinger_bands(df, period=20)
        df_clean = df_with_indicators.dropna()
        
        if len(df_clean) < 12:
            return {
                "is_candidate": False,
                "status": "Insufficient Clean Data ❌",
                "bollinger_bands_signal": "No Signal",
                "data_quality": {
                    "total_months": len(df),
                    "clean_months": len(df_clean),
                    "required_minimum": 12
                }
            }
        
        # Get the last 12 months for analysis (after 20-period indicator calculation)
        analysis_data = df_clean.tail(12)
        
        # Split into the two analysis periods
        last_6_months = analysis_data.tail(6).copy()      # Most recent 6 months (Condition 1)
        months_7_to_12 = analysis_data.iloc[-12:-6].copy() # Months 7-12 before recent (Condition 2)
        
        # CONDITION 1: Recent Performance (Last 6 months)
        # Candle body (both open and close) must be between SMA20 and UpperBB20
        condition1_results = []
        c1_matches = 0
        
        for i, (idx, row) in enumerate(last_6_months.iterrows()):
            # Check if entire candle body is between SMA20 and UpperBB20
            candle_min = min(row['Open'], row['Close'])
            candle_max = max(row['Open'], row['Close'])
            
            condition_met = (candle_min > row['SMA20']) and (candle_max < row['UpperBB20'])
            if condition_met:
                c1_matches += 1
            
            condition1_results.append({
                "Open": float(row['Open']),
                "Close": float(row['Close']),
                "SMA20": float(row['SMA20']),
                "UpperBB20": float(row['UpperBB20'])
            })
        
        # CONDITION 2: Historical Strength (Months 7-12)
        # Each month's close > previous month's close AND candle touches UpperBB20
        condition2_results = []
        c2_matches = 0
        
        for i, (idx, row) in enumerate(months_7_to_12.iterrows()):
            # Check growth (current close > previous close)
            growth_ok = True
            if i > 0:
                prev_close = months_7_to_12.iloc[i-1]['Close']
                growth_ok = row['Close'] > prev_close
            
            # Check Upper BB touch (close or high within 1% of UpperBB20)
            close_touch = abs(row['Close'] - row['UpperBB20']) / row['UpperBB20'] <= 0.01
            high_touch = abs(row['High'] - row['UpperBB20']) / row['UpperBB20'] <= 0.01
            bb_touch_ok = close_touch or high_touch
            
            month_condition_met = growth_ok and bb_touch_ok
            if month_condition_met:
                c2_matches += 1
            
            condition2_results.append({
                "Close": float(row['Close']),
                "High": float(row['High']),
                "UpperBB20": float(row['UpperBB20'])
            })
        
        # Calculate overall results
        condition1_met = c1_matches == 6  # All 6 months must pass
        condition2_met = c2_matches == 6  # All 6 months must pass
        
        match_score = round((c1_matches + c2_matches) / 12 * 100, 1)
        is_candidate = condition1_met and condition2_met
        
        # Determine status
        if is_candidate:
            status = "Perfect Match ✅"
            signal = "Both Conditions Met"
        elif match_score >= 75:
            status = "Strong Candidate ⭐"
            signal = "Strong Signal"
        elif match_score >= 50:
            status = "Moderate Candidate ⚡"
            signal = "Moderate Signal"
        elif match_score >= 25:
            status = "Weak Match ⚠️"
            signal = "Weak Signal"
        else:
            status = "Not a candidate ❌"
            signal = "No Signal"
        
        return {
            "is_candidate": is_candidate,
            "status": status,
            "bollinger_bands_signal": signal,
            "condition1_met": condition1_met,
            "condition2_met": condition2_met,
            "c1_month_matches": c1_matches,
            "c2_month_matches": c2_matches,
            "match_score": match_score,
            "last_6_months": condition1_results,
            "months_7_to_12": condition2_results,
            "data_quality": {
                "total_months": len(df),
                "clean_months": len(df_clean),
                "analysis_months": 12,
                "indicator_period": 20,
                "condition1_months": len(last_6_months),
                "condition2_months": len(months_7_to_12)
            },
            "analysis_details": {
                "timeframe": "Monthly analysis (32 months data)",
                "condition1": f"{c1_matches}/6 months meet criteria (candle between SMA20 and UpperBB20)",
                "condition2": f"{c2_matches}/6 months meet criteria (growth + UpperBB20 touch)",
                "data_period": f"{len(df)} months of monthly OHLCV data"
            }
        }
        
    except Exception as e:
        return {
            "is_candidate": False,
            "status": f"Analysis Error: {str(e)} ❌",
            "bollinger_bands_signal": "Error",
            "error": str(e),
            "data_quality": {
                "total_months": len(df) if 'df' in locals() else 0,
                "clean_months": 0
            }
        }
