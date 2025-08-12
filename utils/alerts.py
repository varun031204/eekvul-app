import pandas as pd

def check_bband_breakouts(df):
    alerts = []

    # Skip if dataframe is empty
    if df.empty:
        return alerts

    # Check if required columns exist
    required_cols = ['Close', 'UpperBB', 'LowerBB']
    for col in required_cols:
        if col not in df.columns:
            return alerts

    # Try to drop rows with NaN values safely
    try:
        df_clean = df.dropna(subset=required_cols)
        if df_clean.empty:
            return alerts
    except (KeyError, ValueError):
        return alerts

    # Extract last row safely as scalars
    last_close = df_clean['Close'].iloc[-1]
    last_upper = df_clean['UpperBB'].iloc[-1]
    last_lower = df_clean['LowerBB'].iloc[-1]

    # Check for breakout
    if pd.notna(last_close) and pd.notna(last_upper) and last_close > last_upper:
        alerts.append("Close just broke above Upper BB")
    if pd.notna(last_close) and pd.notna(last_lower) and last_close < last_lower:
        alerts.append("Close just fell below Lower BB")

    return alerts
