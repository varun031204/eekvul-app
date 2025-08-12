from flask import Flask, render_template, request, redirect, url_for, jsonify
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio
import json
import os
from datetime import datetime, timedelta
from utils.data_fetch import fetch_ohlcv
from utils.indicators import compute_sma, compute_bbands

app = Flask(__name__)

DATA_DIR = "data"
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

# -------------------------------
# Global variables
# -------------------------------
tickers = []
results = {}
progress = {"current": "", "completed": 0, "total": 0, "done": True}

# -------------------------------
# Utility Functions
# -------------------------------
def get_latest_ticker_file():
    """Get the most recent Nifty 500 tickers JSON file."""
    files = sorted(
        [f for f in os.listdir(DATA_DIR) if f.startswith("nifty500_tickers_")],
        reverse=True
    )
    return os.path.join(DATA_DIR, files[0]) if files else None

def get_latest_results_file():
    """Get the most recent scan results JSON file."""
    files = sorted(
        [f for f in os.listdir(DATA_DIR) if f.startswith("results_")],
        reverse=True
    )
    return os.path.join(DATA_DIR, files[0]) if files else None

def load_tickers():
    """Load tickers from the latest tickers file."""
    file = get_latest_ticker_file()
    if file:
        with open(file, "r") as f:
            data = json.load(f)
            return data.get("tickers", [])
    return []

def make_json_safe(obj):
    """Convert non-serializable types to JSON-safe values."""
    if isinstance(obj, (np.integer, np.int64, np.int32)):
        return int(obj)
    elif isinstance(obj, (np.floating, np.float64, np.float32)):
        return float(obj)
    elif isinstance(obj, (np.ndarray, pd.Series)):
        return obj.tolist()
    elif isinstance(obj, (pd.Timestamp, datetime.date, datetime.datetime)):
        return obj.isoformat()
    elif pd.isna(obj):
        return None
    return str(obj)

def save_results(results):
    """Save scan results to JSON, ensuring safe serialization."""
    today_str = datetime.datetime.now().strftime("%Y-%m-%d")
    path = os.path.join(DATA_DIR, f"results_{today_str}.json")
    safe_results = json.loads(json.dumps(results, default=make_json_safe))
    with open(path, "w") as f:
        json.dump(
            {"scan_date": today_str, "companies": safe_results},
            f,
            indent=4
        )

def analyze_conditions(df):
    """
    Analyze the two conditions based on corrected mathematical requirements.
    
    Args:
        df: DataFrame with 12 months of data, including OHLC, SMA6, UpperBB6, LowerBB6
        
    Returns:
        dict: Analysis results for both conditions
    """
    try:
        # Condition 1: Past 2 months (last 2 rows) - candle between SMA6 and UpperBB6
        last_2_months = df.tail(2)
        condition1_met = True
        
        for _, row in last_2_months.iterrows():
            close = row['Close']
            sma6 = row['SMA6'] 
            upper_bb6 = row['UpperBB6']
            
            # Check if close is between SMA6 and UpperBB6
            if not (sma6 <= close <= upper_bb6):
                condition1_met = False
                break
        
        # Condition 2: Months 7-12 (6 months ago)
        # Each month's close > previous month's close AND close touches UpperBB6
        months_7_to_12 = df.iloc[0:6]  # First 6 rows represent months 7-12 ago
        condition2_met = True
        
        # Check each month's close is higher than previous
        for i in range(1, len(months_7_to_12)):
            current_close = months_7_to_12.iloc[i]['Close']
            previous_close = months_7_to_12.iloc[i-1]['Close']
            
            if current_close <= previous_close:
                condition2_met = False
                break
        
        # Also check that candles touch UpperBB6 (within 1% tolerance)
        if condition2_met:
            for _, row in months_7_to_12.iterrows():
                close = row['Close']
                upper_bb6 = row['UpperBB6']
                
                # Check if close is within 1% of UpperBB6 (touching)
                tolerance = 0.01 * upper_bb6
                if abs(close - upper_bb6) > tolerance:
                    condition2_met = False
                    break
        
        return {
            "condition1_met": condition1_met,
            "condition2_met": condition2_met,
            "last_2_months": last_2_months[['Close', 'SMA6', 'UpperBB6']].to_dict('records'),
            "months_7_to_12": months_7_to_12[['Close', 'UpperBB6']].to_dict('records')
        }
        
    except Exception as e:
        print(f"❌ Error in analyze_conditions: {e}")
        return {
            "condition1_met": False,
            "condition2_met": False,
            "error": str(e)
        }

def run_scan(selected_tickers):
    """
    Run the stock scan with corrected mathematical requirements.
    Fetches 18 months of data and uses 6-period indicators.
    """
    global progress, results
    results = {}
    progress = {"current": "", "completed": 0, "total": len(selected_tickers), "done": False}

    print(f"🔍 Starting scan for {len(selected_tickers)} tickers with 18-month data...")

    for i, ticker in enumerate(selected_tickers):
        progress["current"] = ticker
        progress["completed"] = i

        print(f"📈 Processing {ticker} ({i+1}/{len(selected_tickers)})...")

        try:
            # Fetch 18 months of data
            df = fetch_ohlcv(ticker, period="18mo")
            
            if df is None or df.empty:
                results[ticker] = {
                    "status": "No Data Available ❌",
                    "ohlc": [],
                    "analysis": {}
                }
                continue

            # Reset index to get Date column
            df = df.reset_index()

            # Compute indicators using 6-period window
            df["SMA6"] = compute_sma(df["Close"], window=6)
            upper_bb, lower_bb = compute_bbands(df["Close"], window=6, n_std=2)
            df["UpperBB6"] = upper_bb
            df["LowerBB6"] = lower_bb

            # Keep only the last 12 months for analysis (after indicators are computed)
            df_analysis = df.iloc[-12:].copy()
            df_analysis = df_analysis.dropna()

            if len(df_analysis) < 12:
                results[ticker] = {
                    "status": "Insufficient Clean Data ❌",
                    "ohlc": [],
                    "analysis": {}
                }
                continue

            print(f"📊 {ticker}: Analysis data rows: {len(df_analysis)}")

            # Check conditions
            analysis_result = analyze_conditions(df_analysis)
            fits_criteria = analysis_result["condition1_met"] and analysis_result["condition2_met"]
            
            status = "Fits in Range ✅" if fits_criteria else "Doesn't Match ❌"

            # Store JSON-safe data
            ohlc_data = json.loads(df_analysis.to_json(orient="records", date_format="iso"))
            results[ticker] = {
                "status": status,
                "ohlc": ohlc_data,
                "analysis": analysis_result
            }
            print(f"✅ {ticker}: {status} - C1: {analysis_result['condition1_met']}, C2: {analysis_result['condition2_met']}")

        except Exception as e:
            print(f"❌ Error processing {ticker}: {e}")
            results[ticker] = {
                "status": f"Error: {str(e)} ❌",
                "ohlc": [],
                "analysis": {}
            }

    progress["done"] = True
    progress["completed"] = len(selected_tickers)
    save_results(results)
    print(f"🎯 Scan complete! Results saved.")

# -------------------------------
# Routes
# -------------------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/select")
def select():
    global tickers
    tickers = load_tickers()
    return render_template("select.html", tickers=tickers)

@app.route("/scan", methods=["POST"])
def scan():
    global tickers
    selected = request.form.getlist("tickers")
    if not selected:
        return redirect(url_for("select"))
    
    run_scan(selected)
    return redirect(url_for("results"))

@app.route("/results")
def results_view():
    file = get_latest_results_file()
    if file:
        with open(file, "r") as f:
            data = json.load(f)
            scan_results = data.get("companies", {})
            scan_date = data.get("scan_date", "Unknown")
    else:
        scan_results = {}
        scan_date = "No scan data"
    
    return render_template("results.html", results=scan_results, scan_date=scan_date)

@app.route("/chart/<ticker>")
def chart(ticker):
    file = get_latest_results_file()
    if not file:
        return f"No scan results found", 404
    
    with open(file, "r") as f:
        results = json.load(f).get("companies", {})
    
    if ticker not in results:
        return f"No data for {ticker}", 404

    df = pd.DataFrame(results[ticker]["ohlc"])
    if "Date" in df.columns:
        df.index = pd.to_datetime(df["Date"])

    fig = go.Figure()

    # ✅ Candlestick if all OHLC columns exist
    if all(col in df.columns for col in ["Open", "High", "Low", "Close"]):
        fig.add_trace(go.Candlestick(
            x=df.index,
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name="Candlestick"
        ))
    else:
        print("⚠️ Missing OHLC data for:", ticker)
        # Fallback: line chart for Close
        if "Close" in df.columns:
            fig.add_trace(go.Scatter(
                x=df.index,
                y=df["Close"],
                mode="lines+markers",
                name="Close"
            ))

    # ✅ Add SMA and BB if present
    if "SMA6" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["SMA6"], mode="lines", name="SMA6"))
    if "UpperBB6" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["UpperBB6"], mode="lines", name="Upper BB6", line=dict(dash="dash")))
    if "LowerBB6" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["LowerBB6"], mode="lines", name="Lower BB6", line=dict(dash="dash")))

    fig.update_layout(template="plotly_white", xaxis_rangeslider_visible=True)
    chart_html = pio.to_html(fig, full_html=False, include_plotlyjs="cdn")
    return render_template("chart.html", chart_html=chart_html, ticker=ticker)

@app.route("/progress")
def progress_status():
    return jsonify(progress)

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
