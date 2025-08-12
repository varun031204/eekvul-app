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
                status = "Fits in Range ✅" if fits_criteria else "Doesn't Match ❌"

                # Store JSON-safe data
                ohlc_data = json.loads(df_analysis.to_json(orient="records", date_format="iso"))
                results[ticker] = {
                    "status": status,
                    "ohlc": ohlc_data,
                    "analysis": analysis_result
                }
                print(f"✅ {ticker}: {status} - C1: {analysis_result['condition1_met']}, C2: {analysis_result['condition2_met']}")port json
import datetime
import requests
import io
from utils.data_fetch import fetch_ohlcv
from utils.indicators import compute_sma, compute_bbands
from utils.alerts import check_bband_breakouts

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

# -------------------------------
# Routes
# -------------------------------
@app.route("/")
def dashboard():
    """Main dashboard with scan status."""
    global results, progress

    if not results:
        results_file = get_latest_results_file()
        if results_file:
            with open(results_file, "r") as f:
                results = json.load(f)["companies"]
        else:
            results = {ticker: {"status": "Pending"} for ticker in tickers}

    progress.update({
        "done": True,
        "completed": len([v for v in results.values() if v['status'] != 'Pending']),
        "total": len(tickers)
    })
    return render_template("dashboard.html", results=results, progress=progress)

@app.route("/refresh_tickers")
def refresh_tickers():
    """Fetch fresh tickers and save them."""
    url = "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv"
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers, timeout=10)
    if response.status_code != 200:
        return f"Error fetching tickers: {response.status_code}", 500

    df = pd.read_csv(io.StringIO(response.text))
    new_tickers = [symbol.strip() + ".NS" for symbol in df["Symbol"]]
    today_str = datetime.datetime.now().strftime("%Y-%m-%d")
    path = os.path.join(DATA_DIR, f"nifty500_tickers_{today_str}.json")
    with open(path, "w") as f:
        json.dump({"last_updated": today_str, "tickers": new_tickers}, f, indent=4)

    global tickers, results
    tickers = new_tickers
    results = {ticker: {"status": "Pending"} for ticker in tickers}
    return redirect(url_for("dashboard"))

@app.route("/start_scan", methods=["POST"])
def start_scan():
    """Start a new scan and redirect to loading page."""
    global progress
    progress.update({"current": "", "completed": 0, "total": len(tickers), "done": False})
    return redirect(url_for("loading"))

@app.route("/loading")
def loading():
    """Show loading screen."""
    return render_template("loading.html")

@app.route("/scan_progress")
def scan_progress():
    """Return scan progress as JSON."""
    safe_progress = json.loads(json.dumps(progress, default=make_json_safe))
    return jsonify(safe_progress)

@app.route("/run_scan")
def run_scan():
    global results, progress
    results = {}

    # ✅ Test with 500 tickers
    test_tickers = tickers[:500]
    progress.update({"total": len(test_tickers), "completed": 0})

    try:
        for idx, ticker in enumerate(test_tickers, 1):
            progress.update({"current": ticker, "completed": idx, "done": False})
            print(f"🔄 Scanning {ticker}")

            try:
                end_date = datetime.date.today()
                start_date = end_date - datetime.timedelta(days=18*30)  # ~18 months

                # Fetch monthly data
                df = fetch_ohlcv(ticker, start=start_date.strftime("%Y-%m-%d"), interval="1mo")
                print(f"✅ {ticker}: Fetched {len(df)} rows (monthly)")

                if df is None or df.empty or "Close" not in df or len(df) < 18:
                    results[ticker] = {
                        "status": "Insufficient Data ❌",
                        "ohlc": [],
                        "analysis": {}
                    }
                    continue

                # Compute indicators
                df["SMA20"] = compute_sma(df["Close"], window=6).reindex(df.index)
                upper_bb, lower_bb = compute_bbands(df["Close"], window=6, n_std=2)
                df["UpperBB"] = upper_bb.reindex(df.index)
                df["LowerBB"] = lower_bb.reindex(df.index)
                df.dropna(inplace=True)
                df.reset_index(inplace=True)

                print(f"📊 {ticker}: Cleaned rows (monthly): {len(df)}")

                fits_criteria = meets_criteria(df)
                status = "Fits in Range ✅" if fits_criteria else "Doesn’t Match ❌"

                # Store JSON-safe data (even partial data)
                ohlc_data = json.loads(df.to_json(orient="records", date_format="iso"))
                results[ticker] = {
                    "status": status,
                    "ohlc": ohlc_data
                }
                print(f"✅ {ticker}: Stored with status {status}")

            except Exception as e:
                # Store error but keep progress
                results[ticker] = {
                    "status": f"Error: {e}",
                    "ohlc": [],
                    "analysis": {}
                }
                print(f"🚨 {ticker}: Error {e}")

    finally:
        save_results(results)
        progress.update({"done": True})
        print("✅ Scan complete. Results saved.")
    return jsonify({"status": "complete"})




@app.route("/chart/<ticker>")
def chart(ticker):
    """Show candlestick chart for selected ticker (fallback to line if OHLC missing)."""
    if ticker not in results or "ohlc" not in results[ticker]:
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


# -------------------------------
# Screening Criteria
# -------------------------------
def analyze_conditions(df):
    """
    Analyze conditions for the last 12 months of data.
    
    Args:
        df: DataFrame with Date, Open, High, Low, Close, SMA6, UpperBB6, LowerBB6 columns
        
    Returns:
        dict: Analysis results with condition details
    """
    result = {
        "condition1_met": False,
        "condition2_met": False,
        "condition1_details": {},
        "condition2_details": {},
        "months_analyzed": len(df)
    }
    
    if len(df) < 12:
        return result
    
    # Condition 1: Past 2 months - Candle between SMA and Upper BB
    last_2_months = df.iloc[-2:].copy()
    
    # Check if Close is between SMA6 and UpperBB6 for both months
    between_sma_and_bb = (
        (last_2_months["Close"] > last_2_months["SMA6"]) & 
        (last_2_months["Close"] < last_2_months["UpperBB6"])
    )
    
    condition1_count = between_sma_and_bb.sum()
    result["condition1_met"] = condition1_count == 2  # Both months must satisfy
    result["condition1_details"] = {
        "months_satisfied": int(condition1_count),
        "months_required": 2,
        "last_2_months_data": last_2_months[["Date", "Close", "SMA6", "UpperBB6"]].to_dict("records")
    }
    
    # Condition 2: Months 7-12 (6 months ago to 12 months ago)
    months_7_12 = df.iloc[-12:-6].copy()
    
    if len(months_7_12) >= 6:
        # Check if each month's close is higher than the previous month
        months_7_12 = months_7_12.sort_values("Date")  # Ensure chronological order
        close_increases = months_7_12["Close"].diff().dropna() > 0
        increasing_count = close_increases.sum()
        
        # Check if any month's close touches the upper BB (within 1% tolerance)
        touches_upper_bb = (
            abs(months_7_12["Close"] - months_7_12["UpperBB6"]) / months_7_12["UpperBB6"] < 0.01
        ).any()
        
        # Both subconditions must be met
        result["condition2_met"] = (increasing_count >= 5) and touches_upper_bb
        result["condition2_details"] = {
            "increasing_months": int(increasing_count),
            "required_increases": 5,
            "touches_upper_bb": bool(touches_upper_bb),
            "months_7_12_data": months_7_12[["Date", "Close", "UpperBB6"]].to_dict("records")
        }
    
    return result


# -------------------------------
# Initialize
# -------------------------------
if __name__ == "__main__":
    tickers = load_tickers()
    file = get_latest_results_file()
    if file:
        with open(file, "r") as f:
            results = json.load(f)["companies"]
    app.run(debug=True, port=5000)
