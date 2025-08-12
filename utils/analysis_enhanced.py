import pandas as pd
import numpy as np

def calculate_bollinger_bands(df, period=20, std_dev=2):
    """Calculate Bollinger Bands"""
    df = df.copy()
    df['SMA20'] = df['Close'].rolling(window=period).mean()
    std = df['Close'].rolling(window=period).std()
    df['UpperBB20'] = df['SMA20'] + (std * std_dev)
    df['LowerBB20'] = df['SMA20'] - (std * std_dev)
    return df

def analyze_enhanced(df, ticker):
    """
    Enhanced analysis adapted for daily data with Yahoo Finance limitations.
    
    Original Requirements (Monthly):
    - Condition 1: Past 6 months - candle between SMA20 and UpperBB20  
    - Condition 2: Months 7-12 - growth + touches UpperBB20
    
    Adapted for Daily Data:
    - Condition 1: Last 6 days - candle between SMA20 and UpperBB20
    - Condition 2: Previous 6 days - growth + touches UpperBB20
    """
    try:
        # Calculate indicators with shorter period due to limited data
        period = min(10, len(df) // 2)  # Adaptive period based on available data
        if period < 5:
            period = 5
            
        df_with_indicators = calculate_bollinger_bands(df, period=period)
        df_clean = df_with_indicators.dropna()
        
        if len(df_clean) < 8:  # Need at least 8 days for analysis (reduced from 12)
            return {
                "is_candidate": False,
                "status": "Insufficient Clean Data ❌",
                "bollinger_bands_signal": "No Signal",
                "data_quality": {
                    "total_rows": len(df),
                    "clean_rows": len(df_clean),
                    "required_minimum": 8,
                    "indicator_period": period
                }
            }
        
        # Condition 1: Recent Performance (Last 3 days instead of 6 months)
        # FIXED: Bollinger Band condition (Condition 1) – STRICT interpretation
        # The **entire candle body** (i.e., both open and close prices)
        # must lie between the SMA20 and the Upper Bollinger Band 20.
        analysis_days = min(3, len(df_clean) // 2)  # Use 3 days or half available data
        last_days = df_clean.tail(analysis_days)
        
        # Calculate Condition 1 using the correct logic
        last_days = last_days.copy()
        last_days['Condition1'] = (
            (last_days[['Open', 'Close']].min(axis=1) > last_days['SMA20']) &
            (last_days[['Open', 'Close']].max(axis=1) < last_days['UpperBB20'])
        )
        
        condition1_met = last_days['Condition1'].all()
        c1_day_matches = last_days['Condition1'].sum()
        
        # Condition 2: Historical Strength (Previous days before last analysis_days)
        # This condition is only satisfied if ALL of the following are true:
        # 1. Each day's close is higher than the previous day's close (strict upward trend)
        # 2. In each day, the candle must touch the Upper Bollinger Band (either close or high within 1%)
        if len(df_clean) >= (analysis_days * 2):
            previous_days = df_clean.iloc[-(analysis_days*2):-analysis_days]
        else:
            previous_days = df_clean.iloc[:-analysis_days] if len(df_clean) > analysis_days else df_clean.iloc[:0]
        
        condition2_met = True
        c2_day_matches = 0
        
        if len(previous_days) >= 2:  # Need at least 2 days for growth comparison
            # Check that all consecutive growth steps are positive
            growth_ok = True
            for i in range(1, len(previous_days)):
                current_close = float(previous_days.iloc[i]['Close'])
                prev_close = float(previous_days.iloc[i-1]['Close'])
                if current_close <= prev_close:
                    growth_ok = False
                    break
            
            # Check that each day's high or close is within 1% of UpperBB20
            bb_touch_ok = True
            for _, row in previous_days.iterrows():
                close_price = float(row['Close'])
                high_price = float(row['High'])
                upper_bb20 = float(row['UpperBB20'])
                
                close_touch = abs(close_price - upper_bb20) / upper_bb20 <= 0.01  # Within 1%
                high_touch = abs(high_price - upper_bb20) / upper_bb20 <= 0.01    # Within 1%
                
                if not (close_touch or high_touch):
                    bb_touch_ok = False
                    break
            
            # Final Condition 2 result
            condition2_met = growth_ok and bb_touch_ok
            
            # Count individual day matches for scoring
            for i, (_, row) in enumerate(previous_days.iterrows()):
                day_passes = True
                
                # Check growth (except for first day)
                if i > 0:
                    current_close = float(row['Close'])
                    previous_close = float(previous_days.iloc[i-1]['Close'])
                    if current_close <= previous_close:
                        day_passes = False
                
                # Check UpperBB20 touch
                close_price = float(row['Close'])
                high_price = float(row['High'])
                upper_bb20 = float(row['UpperBB20'])
                
                close_touch = abs(close_price - upper_bb20) / upper_bb20 <= 0.01  # Within 1%
                high_touch = abs(high_price - upper_bb20) / upper_bb20 <= 0.01    # Within 1%
                
                if not (close_touch or high_touch):
                    day_passes = False
                
                if day_passes:
                    c2_day_matches += 1
        else:
            condition2_met = False
        
        # Determine if stock is a candidate
        is_candidate = condition1_met and condition2_met
        
        # Calculate match score
        total_matches = c1_day_matches + c2_day_matches
        max_possible = analysis_days + len(previous_days)  # Dynamic based on available data
        match_score = round((total_matches / max_possible) * 100, 2) if max_possible > 0 else 0
        
        # Determine status
        if is_candidate:
            status = "Perfect Match ✅"
        elif match_score >= 70:
            status = "Strong Candidate 🟡"
        elif match_score >= 50:
            status = "Moderate Candidate 🟠"
        else:
            status = "Weak Match ❌"
        
        # Generate signal description
        if is_candidate:
            signal = "Both Conditions Met"
        elif condition1_met:
            signal = "Recent Performance Good"
        elif condition2_met:
            signal = "Historical Strength Good"
        else:
            signal = "No Strong Signal"
        
        # Generate monthly breakdown data for template compatibility
        # Need exactly 6 months for each condition for template
        last_6_months = []
        
        # Get last 6 months of data for Condition 1
        if len(df_clean) >= 6:
            last_6_data = df_clean.tail(6)
        else:
            # Pad with available data if less than 6 months
            last_6_data = df_clean.tail(len(df_clean))
        
        # Create exactly 6 entries for last_6_months
        for i in range(6):
            if i < len(last_6_data):
                row = last_6_data.iloc[-(i+1)]  # Start from most recent
                last_6_months.append({
                    "Open": float(row['Open']),
                    "Close": float(row['Close']),
                    "SMA20": float(row['SMA20']),
                    "UpperBB20": float(row['UpperBB20'])
                })
            else:
                # Fill missing months with placeholder data
                last_6_months.append({
                    "Open": 0.0,
                    "Close": 0.0,
                    "SMA20": 0.0,
                    "UpperBB20": 0.0
                })
        
        months_7_to_12 = []
        
        # Get months 7-12 data for Condition 2
        if len(df_clean) >= 12:
            months_7_12_data = df_clean.iloc[-12:-6]  # Months 7-12 (before the last 6)
        elif len(df_clean) > 6:
            months_7_12_data = df_clean.iloc[:-6]  # Whatever is available before last 6
        else:
            months_7_12_data = pd.DataFrame()  # No data available
        
        # Create exactly 6 entries for months_7_to_12
        for i in range(6):
            if i < len(months_7_12_data):
                row = months_7_12_data.iloc[-(i+1)]  # Start from most recent
                months_7_to_12.append({
                    "Close": float(row['Close']),
                    "High": float(row['High']),
                    "UpperBB20": float(row['UpperBB20'])
                })
            else:
                # Fill missing months with placeholder data
                months_7_to_12.append({
                    "Close": 0.0,
                    "High": 0.0,
                    "UpperBB20": 0.0
                })

        return {
            "is_candidate": is_candidate,
            "status": status,
            "bollinger_bands_signal": signal,
            "condition1_met": condition1_met,
            "condition2_met": condition2_met,
            "c1_month_matches": c1_day_matches,  # Using "month" for template compatibility
            "c2_month_matches": c2_day_matches,  # Using "month" for template compatibility
            "match_score": match_score,
            "last_6_months": last_6_months,
            "months_7_to_12": months_7_to_12,
            "data_quality": {
                "total_rows": len(df),
                "clean_rows": len(df_clean),
                "analysis_days": len(df_clean),
                "indicator_period": period,
                "condition1_days": len(last_days),
                "condition2_days": len(previous_days)
            },
            "analysis_details": {
                "recent_performance": f"{c1_day_matches}/{analysis_days} days meet criteria",
                "historical_strength": f"{c2_day_matches}/{len(previous_days)} days meet criteria" if len(previous_days) > 0 else "Insufficient data",
                "timeframe": "Daily analysis (adapted from monthly)",
                "note": f"Using {period}-period indicators due to data limitations"
            }
        }
        
    except Exception as e:
        return {
            "is_candidate": False,
            "status": f"Analysis Error: {str(e)} ❌",
            "bollinger_bands_signal": "Error",
            "error": str(e),
            "data_quality": {
                "total_rows": len(df) if 'df' in locals() else 0,
                "clean_rows": 0
            }
        }

