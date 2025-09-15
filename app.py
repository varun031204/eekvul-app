from flask import Flask, render_template, request, redirect, url_for, jsonify
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio
import json
import os
import threading
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from utils.data_fetch import fetch_ohlcv, fetch_monthly_ohlcv
from utils.indicators import compute_sma, compute_bbands
from utils.analysis_enhanced import analyze_enhanced
from utils.analysis_monthly import analyze_monthly
from utils.supabase_client import fetch_companies, get_company_details, save_scan_to_supabase, get_scan_history, get_scan_by_id, start_scan_in_supabase, update_scan_progress, complete_scan_in_supabase

app = Flask(__name__)

DATA_DIR = "data"
SCAN_RESULTS_DIR = "scan_results"
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)
if not os.path.exists(SCAN_RESULTS_DIR):
    os.makedirs(SCAN_RESULTS_DIR)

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
    """Load tickers from Supabase or fallback to file."""
    # Try Supabase first
    supabase_tickers = fetch_companies()
    if supabase_tickers:
        return supabase_tickers
    
    # Fallback to file
    file = get_latest_ticker_file()
    if file:
        with open(file, "r") as f:
            data = json.load(f)
            return data.get("tickers", [])
    return []

def make_json_safe(obj):
    """Convert non-serializable types to JSON-safe values."""
    if isinstance(obj, dict):
        # Handle dictionaries with tuple keys
        new_dict = {}
        for key, value in obj.items():
            if isinstance(key, tuple):
                new_key = "_".join(str(k) for k in key)  # Convert tuple key to string
            else:
                new_key = key
            new_dict[new_key] = make_json_safe(value)
        return new_dict
    elif isinstance(obj, list):
        return [make_json_safe(item) for item in obj]
    elif isinstance(obj, (bool, type(None))):
        return obj  # Keep booleans and None as-is
    elif isinstance(obj, (np.integer, np.int64, np.int32)):
        return int(obj)
    elif isinstance(obj, (np.floating, np.float64, np.float32)):
        return float(obj)
    elif isinstance(obj, (np.ndarray, pd.Series)):
        return obj.tolist()
    elif isinstance(obj, (pd.Timestamp, datetime)):
        return obj.isoformat()
    elif isinstance(obj, tuple):
        return list(obj)  # Convert tuples to lists
    elif pd.isna(obj):
        return None
    elif isinstance(obj, (int, float, str)):
        return obj  # Keep basic types as-is
    return str(obj)  # Convert everything else to string

def save_results(results):
    """Save scan results to JSON, ensuring safe serialization."""
    today_str = datetime.now().strftime("%Y-%m-%d")
    path = os.path.join(DATA_DIR, f"results_{today_str}.json")
    # Process results to make them JSON-safe
    safe_results = make_json_safe(results)
    with open(path, "w") as f:
        json.dump(
            {"scan_date": today_str, "companies": safe_results},
            f,
            indent=4
        )

def save_comprehensive_scan_results(results, selected_tickers=None):
    """Save comprehensive scan results with timestamp and analysis data."""
    timestamp = datetime.now()
    timestamp_str = timestamp.strftime("%Y-%m-%dT%H-%M-%S")
    
    # Calculate summary statistics
    total_companies = len(results)
    perfect_matches = len([r for r in results.values() if "Perfect Match" in r.get("status", "")])
    strong_candidates = len([r for r in results.values() if "Strong Candidate" in r.get("status", "")])
    moderate_candidates = len([r for r in results.values() if "Moderate Candidate" in r.get("status", "")])
    weak_matches = len([r for r in results.values() if "Weak Match" in r.get("status", "")])
    errors = len([r for r in results.values() if "Error" in r.get("status", "")])
    insufficient_data = len([r for r in results.values() if "Insufficient" in r.get("status", "")])
    
    # Create comprehensive scan data
    comprehensive_data = {
        "scan_metadata": {
            "timestamp": timestamp.isoformat(),
            "scan_date": timestamp.strftime("%Y-%m-%d"),
            "scan_time": timestamp.strftime("%H:%M:%S"),
            "total_companies": total_companies,
            "selected_tickers": selected_tickers or [],
            "data_period": "18_months",
            "analysis_version": "enhanced_v3"
        },
        "summary_stats": {
            "perfect_matches": perfect_matches,
            "strong_candidates": strong_candidates,
            "moderate_candidates": moderate_candidates,
            "weak_matches": weak_matches,
            "errors": errors,
            "insufficient_data": insufficient_data,
            "success_rate": round((total_companies - errors - insufficient_data) / total_companies * 100, 1) if total_companies > 0 else 0
        },
        "companies": {}
    }
    
    # Add comprehensive results for each company
    for ticker, result in results.items():
        if "comprehensive" in result:
            comprehensive_data["companies"][ticker] = result["comprehensive"]
        else:
            # Fallback for companies without comprehensive data
            comprehensive_data["companies"][ticker] = {
                "symbol": ticker,
                "status": result.get("status", "Unknown"),
                "error": "Missing comprehensive analysis"
            }
    
    # Save comprehensive scan results
    scan_file = f"scan_{timestamp_str}.json"
    scan_path = os.path.join(SCAN_RESULTS_DIR, scan_file)
    
    # Ensure JSON-safe data
    safe_data = make_json_safe(comprehensive_data)
    
    with open(scan_path, "w") as f:
        json.dump(safe_data, f, indent=2)
    
    # Update latest_scan.json
    latest_path = os.path.join(SCAN_RESULTS_DIR, "latest_scan.json")
    with open(latest_path, "w") as f:
        json.dump(safe_data, f, indent=2)
    
    print(f"📁 Comprehensive scan results saved to: {scan_path}")
    print(f"📌 Latest scan updated: {latest_path}")
    print(f"🎯 Scan complete! Results saved to both formats.")
    print(f"📊 Legacy format: data/results_*.json")
    print(f"📈 Comprehensive format: {scan_path}")
    
    return scan_file
    if scan_metadata:
        comprehensive_data["scan_metadata"].update(scan_metadata)
    
    # Process each company's data
    match_scores = []
    c1_matches = []
    c2_matches = []
    
    for ticker, data in results.items():
        company_data = {
            "ticker": ticker,
            "status": data.get("status", ""),
            "ohlc_data": data.get("ohlc", []),
            "analysis": data.get("analysis", {}),
            "indicators": {},
            "conditions": {}
        }
        
        # Extract indicator data from OHLC if available
        if data.get("ohlc"):
            ohlc_df = pd.DataFrame(data["ohlc"])
            if not ohlc_df.empty:
                # Store indicator values for all months
                for col in ["SMA20", "UpperBB20", "LowerBB20"]:
                    if col in ohlc_df.columns:
                        company_data["indicators"][col] = ohlc_df[col].tolist()
        
        # Extract condition details
        analysis = data.get("analysis", {})
        if analysis:
            company_data["conditions"] = {
                "condition1_met": analysis.get("condition1_met", False),
                "condition2_met": analysis.get("condition2_met", False),
                "c1_month_matches": analysis.get("c1_month_matches", 0),
                "c2_month_matches": analysis.get("c2_month_matches", 0),
                "match_score": analysis.get("match_score", 0.0),
                "last_6_months": analysis.get("last_6_months", []),
                "months_7_to_12": analysis.get("months_7_to_12", [])
            }
            
            # Collect stats for summary
            if "match_score" in analysis:
                match_scores.append(analysis["match_score"])
            if "c1_month_matches" in analysis:
                c1_matches.append(analysis["c1_month_matches"])
            if "c2_month_matches" in analysis:
                c2_matches.append(analysis["c2_month_matches"])
        
        comprehensive_data["companies"][ticker] = make_json_safe(company_data)
    
    # Calculate summary statistics
    if match_scores:
        comprehensive_data["summary_stats"] = {
            "match_scores": {
                "average": round(np.mean(match_scores), 2),
                "median": round(np.median(match_scores), 2),
                "max": round(max(match_scores), 2),
                "min": round(min(match_scores), 2),
                "std": round(np.std(match_scores), 2)
            },
            "condition1_stats": {
                "average_matches": round(np.mean(c1_matches), 2) if c1_matches else 0,
                "total_perfect_matches": sum(1 for x in c1_matches if x == 6)
            },
            "condition2_stats": {
                "average_matches": round(np.mean(c2_matches), 2) if c2_matches else 0,
                "total_perfect_matches": sum(1 for x in c2_matches if x == 6)
            }
        }
    
    # Save to timestamped file
    scan_file_path = os.path.join(SCAN_RESULTS_DIR, f"scan_{timestamp_str}.json")
    with open(scan_file_path, "w") as f:
        json.dump(comprehensive_data, f, indent=4)
    
    # Update latest_scan.json
    latest_scan_path = os.path.join(SCAN_RESULTS_DIR, "latest_scan.json")
    latest_scan_data = {
        "latest_scan_file": f"scan_{timestamp_str}.json",
        "timestamp": timestamp.isoformat(),
        "scan_metadata": comprehensive_data["scan_metadata"]
    }
    with open(latest_scan_path, "w") as f:
        json.dump(latest_scan_data, f, indent=4)
    
    print(f"📁 Comprehensive scan results saved to: {scan_file_path}")
    print(f"📌 Latest scan updated: {latest_scan_path}")
    
    return scan_file_path

def get_all_scan_files():
    """Get list of all scan result files sorted by timestamp (newest first)."""
    if not os.path.exists(SCAN_RESULTS_DIR):
        return []
    
    scan_files = []
    for filename in os.listdir(SCAN_RESULTS_DIR):
        if filename.startswith("scan_") and filename.endswith(".json") and filename != "latest_scan.json":
            file_path = os.path.join(SCAN_RESULTS_DIR, filename)
            try:
                with open(file_path, "r") as f:
                    data = json.load(f)
                    metadata = data.get("scan_metadata", {})
                    scan_files.append({
                        "filename": filename,
                        "path": file_path,
                        "timestamp": metadata.get("timestamp", ""),
                        "scan_date": metadata.get("scan_date", ""),
                        "scan_time": metadata.get("scan_time", ""),
                        "total_companies": metadata.get("total_companies", 0),
                        "matching_companies": metadata.get("matching_companies", 0)
                    })
            except Exception as e:
                print(f"⚠️ Error reading scan file {filename}: {e}")
    
    # Sort by timestamp (newest first)
    scan_files.sort(key=lambda x: x["timestamp"], reverse=True)
    return scan_files

def load_latest_scan_results():
    """Load the most recent scan results if available."""
    latest_scan_path = os.path.join(SCAN_RESULTS_DIR, "latest_scan.json")
    
    if not os.path.exists(latest_scan_path):
        return None, None, None
    
    try:
        with open(latest_scan_path, "r") as f:
            latest_info = json.load(f)
        
        scan_file = latest_info.get("latest_scan_file")
        if not scan_file:
            return None, None, None
        
        scan_file_path = os.path.join(SCAN_RESULTS_DIR, scan_file)
        if not os.path.exists(scan_file_path):
            return None, None, None
        
        with open(scan_file_path, "r") as f:
            scan_data = json.load(f)
        
        # Convert back to the format expected by the templates
        companies = {}
        for ticker, company_data in scan_data.get("companies", {}).items():
            companies[ticker] = {
                "status": company_data.get("status", ""),
                "ohlc": company_data.get("ohlc_data", []),
                "analysis": company_data.get("conditions", {})
            }
        
        scan_metadata = scan_data.get("scan_metadata", {})
        scan_date = scan_metadata.get("scan_date", "Unknown")
        
        return companies, scan_date, scan_metadata
        
    except Exception as e:
        print(f"⚠️ Error loading latest scan results: {e}")
        return None, None, None

def load_specific_scan_results(filename):
    """Load specific scan results by filename."""
    scan_file_path = os.path.join(SCAN_RESULTS_DIR, filename)
    
    if not os.path.exists(scan_file_path):
        return None, None, None
    
    try:
        with open(scan_file_path, "r") as f:
            scan_data = json.load(f)
        
        # Convert back to the format expected by the templates
        companies = {}
        for ticker, company_data in scan_data.get("companies", {}).items():
            companies[ticker] = {
                "status": company_data.get("status", ""),
                "ohlc": company_data.get("ohlc_data", []),
                "analysis": company_data.get("conditions", {})
            }
        
        scan_metadata = scan_data.get("scan_metadata", {})
        scan_date = scan_metadata.get("scan_date", "Unknown")
        
        return companies, scan_date, scan_metadata
        
    except Exception as e:
        print(f"⚠️ Error loading scan results from {filename}: {e}")
        return None, None, None

def analyze_conditions(df):
    """
    Analyze the two conditions based on correct requirements.
    
    Args:
        df: DataFrame with 12 months of data, including OHLC, SMA20, UpperBB20, LowerBB20
        
    Returns:
        dict: Analysis results for both conditions
    """
    try:
        # Condition 1: Past 6 months (last 6 rows) - both open and close between SMA20 and UpperBB20
        last_6_months = df.tail(6)
        condition1_met = True
        c1_month_matches = 0
        
        for _, row in last_6_months.iterrows():
            open_price = row['Open'].item() if hasattr(row['Open'], 'item') else row['Open']
            close = row['Close'].item() if hasattr(row['Close'], 'item') else row['Close']
            sma20 = row['SMA20'].item() if hasattr(row['SMA20'], 'item') else row['SMA20']
            upper_bb20 = row['UpperBB20'].item() if hasattr(row['UpperBB20'], 'item') else row['UpperBB20']
            
            # Check if both open and close are between SMA20 and UpperBB20
            candle_low = min(open_price, close)
            candle_high = max(open_price, close)
            if candle_low > sma20 and candle_high < upper_bb20:
                c1_month_matches += 1
            else:
                condition1_met = False
        
        # Condition 2: Historical Strength (Months -12 to -7)
        # 1. Each month's close > previous month's close (strict upward trend)
        # 2. Each month's candle touches UpperBB20 (close OR high within 1%)
        months_7_to_12 = df.tail(12).head(6)  # Months -12 to -7
        condition2_met = True
        c2_month_matches = 0
        
        # Check growth and BB touch for each month
        for i in range(len(months_7_to_12)):
            month_passes = True
            row = months_7_to_12.iloc[i]
            
            # Check growth (except for first month)
            if i > 0:
                current_close = row['Close'].item() if hasattr(row['Close'], 'item') else row['Close']
                previous_close = months_7_to_12.iloc[i-1]['Close'].item() if hasattr(months_7_to_12.iloc[i-1]['Close'], 'item') else months_7_to_12.iloc[i-1]['Close']
                
                if current_close <= previous_close:
                    month_passes = False
                    condition2_met = False
            
            # Check BB touch
            close = row['Close'].item() if hasattr(row['Close'], 'item') else row['Close']
            high = row['High'].item() if hasattr(row['High'], 'item') else row['High']
            upper_bb20 = row['UpperBB20'].item() if hasattr(row['UpperBB20'], 'item') else row['UpperBB20']
            
            close_touch = abs(close - upper_bb20) / upper_bb20 <= 0.01
            high_touch = abs(high - upper_bb20) / upper_bb20 <= 0.01
            
            if not (close_touch or high_touch):
                month_passes = False
                condition2_met = False
            
            # Count month as match if it passes both growth and BB touch (or first month with just BB touch)
            if month_passes:
                c2_month_matches += 1
        
        # Calculate match score
        total_matches = c1_month_matches + c2_month_matches
        match_score = round((total_matches / 12) * 100, 2)
        
        return {
            "condition1_met": condition1_met,
            "condition2_met": condition2_met,
            "c1_month_matches": c1_month_matches,
            "c2_month_matches": c2_month_matches,
            "match_score": match_score,
            "last_6_months": last_6_months[['Open', 'Close', 'SMA20', 'UpperBB20']].reset_index(drop=True).to_dict('records'),
            "months_7_to_12": months_7_to_12[['Close', 'High', 'UpperBB20']].reset_index(drop=True).to_dict('records')
        }
        
    except Exception as e:
        print(f"❌ Error in analyze_conditions: {e}")
        return {
            "condition1_met": False,
            "condition2_met": False,
            "c1_month_matches": 0,
            "c2_month_matches": 0,
            "match_score": 0.0,
            "error": str(e)
        }

def run_scan(selected_tickers):
    """
    Run the stock scan with Supabase integration for real-time tracking.
    """
    global progress, results
    
    # Start scan in Supabase
    scan_id = start_scan_in_supabase(selected_tickers)
    
    # Initialize progress
    if not progress.get("selected_tickers"):
        progress = {
            "current": "", 
            "completed": 0, 
            "total": len(selected_tickers), 
            "done": False,
            "cancelled": False,
            "selected_tickers": selected_tickers,
            "scan_id": scan_id
        }
    
    print(f"🔍 Starting scan for {len(selected_tickers)} tickers (Scan ID: {scan_id})...")

    for i, ticker in enumerate(selected_tickers):
        # Check for cancellation
        if progress.get("cancelled"):
            print("❌ Scan cancelled by user")
            progress["done"] = True
            return results
            
        progress["current"] = ticker
        progress["completed"] = i
        
        # Update progress in Supabase
        if scan_id:
            progress_percent = int((i / len(selected_tickers)) * 100)
            update_scan_progress(scan_id, progress_percent, ticker)

        print(f"📈 Processing {ticker} ({i+1}/{len(selected_tickers)})...")

        try:
            # Fetch available data (Yahoo Finance NSE data is limited to ~1-2 months currently)
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=60)  # 2 months - max available
            df = fetch_ohlcv(ticker, start=start_date.strftime("%Y-%m-%d"), interval="1d")  # Use daily data
            
            if df is None or df.empty:
                results[ticker] = {
                    "status": "No Data Available ❌",
                    "ohlc": [],
                    "analysis": {},
                    "comprehensive": {
                        "symbol": ticker,
                        "error": "No data available from yfinance"
                    }
                }
                continue

            # Reset index to get Date column
            df = df.reset_index()

            # Use adaptive indicators based on available data
            indicator_period = min(10, len(df) // 2) if len(df) >= 10 else 5
            df["SMA20"] = compute_sma(df["Close"], window=indicator_period)
            upper_bb, lower_bb = compute_bbands(df["Close"], window=indicator_period, n_std=2)
            df["UpperBB20"] = upper_bb
            df["LowerBB20"] = lower_bb

            # Keep only the data after indicators are computed (drop NaN values)
            df_clean = df.dropna()
            
            # Use all available clean data for analysis
            df_analysis = df_clean.copy()

            print(f"📊 {ticker}: Raw data: {len(df)}, Clean data: {len(df_analysis)}, Indicator period: {indicator_period}")

            if len(df_analysis) < 8:  # Reduced minimum requirement for daily analysis
                results[ticker] = {
                    "status": "Insufficient Clean Data ❌",
                    "ohlc": [],
                    "analysis": {},
                    "comprehensive": {
                        "symbol": ticker,
                        "error": "Insufficient data for analysis",
                        "data_rows": len(df_analysis),
                        "required_minimum": 8
                    }
                }
                continue

            print(f"📊 {ticker}: Analysis data rows: {len(df_analysis)}")

            # Simplified analysis using our enhanced function
            try:
                analysis_result = analyze_enhanced(df_analysis, ticker)
                
                # Determine status based on analysis
                if analysis_result["is_candidate"]:
                    status = "Candidate ✅"
                else:
                    status = "Not a candidate ❌"

                # Store results (both old format for compatibility and new comprehensive format)
                df_analysis_safe = df_analysis.reset_index(drop=True)
                ohlc_data = df_analysis_safe.to_dict('records')
                ohlc_data = make_json_safe(ohlc_data)
                
                # Legacy analysis format for backward compatibility
                legacy_analysis = {
                    "condition1_met": analysis_result["is_candidate"],
                    "condition2_met": analysis_result["is_candidate"],
                    "overall_score": 80 if analysis_result["is_candidate"] else 20,
                    "match_status": status
                }
                
                # Comprehensive result
                comprehensive_result = {
                    "symbol": ticker,
                    "status": status,
                    "analysis": analysis_result,
                    "timestamp": datetime.now().isoformat(),
                    "data_period": f"{len(df_analysis)} days",
                    "data_quality": "Good" if len(df_analysis) > 30 else "Limited"
                }
                
                results[ticker] = {
                    "status": status,
                    "ohlc": ohlc_data,
                    "analysis": legacy_analysis,
                    "comprehensive": comprehensive_result
                }
                
                print(f"✅ {ticker}: {status} - BB: {analysis_result['bollinger_bands_signal']}")
                
            except Exception as analysis_error:
                print(f"❌ Analysis error for {ticker}: {analysis_error}")
                results[ticker] = {
                    "status": f"Analysis Error ❌",
                    "ohlc": [],
                    "analysis": {"error": str(analysis_error)},
                    "comprehensive": {
                        "symbol": ticker,
                        "error": f"Analysis failed: {str(analysis_error)}"
                    }
                }

        except Exception as e:
            print(f"❌ Error processing {ticker}: {e}")
            results[ticker] = {
                "status": f"Error: {str(e)} ❌",
                "ohlc": [],
                "analysis": {},
                "comprehensive": {
                    "symbol": ticker,
                    "error": f"Data fetch failed: {str(e)}"
                }
            }

    progress["done"] = True
    progress["completed"] = len(selected_tickers)
    progress["current"] = ""  # Clear current ticker when scan is complete
    
    # Complete scan in Supabase
    if scan_id:
        complete_scan_in_supabase(scan_id, results)
    
    # Save to local files (for compatibility)
    save_results(results)
    save_comprehensive_scan_results(results, selected_tickers)
    
    # Also save with detailed tracking
    backup_scan_id = save_scan_to_supabase(results, selected_tickers)
    
    print(f"🎯 Scan complete! Results saved.")
    if scan_id:
        print(f"📊 Supabase scan ID: {scan_id}")
    print(f"📈 Local backup saved")
    return results

def load_latest_scan_on_startup():
    """Load latest scan results on app startup if available."""
    global results
    latest_path = os.path.join(SCAN_RESULTS_DIR, "latest_scan.json")
    if os.path.exists(latest_path):
        try:
            with open(latest_path, "r") as f:
                latest_scan = json.load(f)
            
            # Convert comprehensive format back to legacy format for compatibility
            if "companies" in latest_scan:
                for ticker, comp_data in latest_scan["companies"].items():
                    if "match_analysis" in comp_data:
                        match_analysis = comp_data["match_analysis"]
                        if match_analysis["condition1_pass"] and match_analysis["condition2_pass"]:
                            status = "Perfect Match ✅"
                        elif match_analysis["overall_score"] >= 70:
                            status = "Strong Candidate 🟡"
                        elif match_analysis["overall_score"] >= 50:
                            status = "Moderate Candidate 🟠"
                        else:
                            status = "Weak Match ❌"
                        
                        results[ticker] = {
                            "status": status,
                            "ohlc": comp_data.get("ohlc_data", []),
                            "analysis": {
                                "condition1_met": match_analysis["condition1_pass"],
                                "condition2_met": match_analysis["condition2_pass"],
                                "overall_score": match_analysis["overall_score"],
                                "match_status": match_analysis["match_status"]
                            }
                        }
            
            print(f"Loaded latest scan results: {len(results)} companies")
            
        except Exception as e:
            print(f"Error loading latest scan: {e}")

# Load latest scan on startup
load_latest_scan_on_startup()

# -------------------------------
# Routes
# -------------------------------
@app.route("/")
def index():
    # Get last scan info for the home page
    last_scan_info = None
    try:
        scans = get_all_scan_files()
        if scans:
            latest_scan = scans[0]  # Most recent scan
            last_scan_info = {
                'date': latest_scan['scan_date'],
                'time': latest_scan['scan_time'],
                'total_companies': latest_scan['total_companies'],
                'matching_companies': latest_scan['matching_companies'],
                'filename': latest_scan['filename']
            }
    except Exception as e:
        print(f"Error getting last scan info: {e}")
        last_scan_info = None
    
    return render_template("index.html", last_scan_info=last_scan_info)

@app.route("/select")
def select():
    global tickers
    tickers = load_tickers()
    
    # Create metadata
    metadata = {
        'total_companies': len(tickers),
        'data_source': 'Supabase' if fetch_companies() else 'Local File',
        'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M')
    }
    
    return render_template("select.html", tickers=tickers, metadata=metadata)

@app.route("/scan", methods=["POST"])
def scan():
    global tickers, progress
    selected = request.form.getlist("tickers")
    if not selected:
        return redirect(url_for("select"))
    
    # Initialize progress and results for live scanning
    progress = {
        "current": "", 
        "completed": 0, 
        "total": len(selected), 
        "done": False,
        "cancelled": False,
        "selected_tickers": selected
    }
    
    # Clear previous results
    global results
    results = {}
    
    # Redirect to live scanning page
    return redirect(url_for("live_scan"))

@app.route("/live_scan")
def live_scan():
    """Live scanning page that shows results as they're processed"""
    global progress
    if not progress.get("selected_tickers"):
        return redirect(url_for("select"))
    
    return render_template("live_scan.html", 
                         total_tickers=progress["total"],
                         selected_tickers=progress["selected_tickers"])

@app.route("/start_scan", methods=["POST"])
def start_scan():
    """Start the actual scanning process in the background"""
    global progress
    if progress.get("selected_tickers") and not progress.get("done"):
        # Start scanning in a separate thread to avoid blocking
        scan_thread = threading.Thread(target=run_scan, args=(progress["selected_tickers"],))
        scan_thread.daemon = True
        scan_thread.start()
        return jsonify({"status": "started"})
    return jsonify({"status": "error", "message": "No scan to start"})

@app.route("/cancel_scan", methods=["POST"])
def cancel_scan():
    """Cancel the ongoing scan"""
    global progress
    progress["cancelled"] = True
    progress["done"] = True
    return jsonify({"status": "cancelled"})

@app.route("/live_progress")
def live_progress():
    """Get current scan progress and results with Supabase sync"""
    global progress, results
    
    # Get latest progress from Supabase if scan_id exists
    if progress.get("scan_id"):
        try:
            scan_data = get_scan_by_id(progress["scan_id"])
            if scan_data:
                progress["supabase_progress"] = scan_data.get("progress", 0)
                progress["supabase_status"] = scan_data.get("status", "unknown")
        except Exception as e:
            print(f"Error syncing with Supabase: {e}")
    
    # Convert to JSON-safe format
    safe_progress = make_json_safe(progress)
    safe_results = make_json_safe(results)
    
    return jsonify({
        "progress": safe_progress,
        "results": safe_results
    })

@app.route("/results")
def results_view():
    """Show results from Supabase or local files"""
    try:
        # Try to get latest scan from Supabase first
        supabase_scans = get_scan_history()
        scan_results = None
        scan_date = "Unknown"
        scan_metadata = {}
        
        if supabase_scans:
            latest_scan = supabase_scans[0]
            scan_results = json.loads(latest_scan['results'])
            scan_date = latest_scan['scan_date']
            scan_metadata = {
                'total_companies': latest_scan['total_companies'],
                'data_source': 'Supabase',
                'scan_id': latest_scan['id']
            }
        else:
            # Fallback to local files
            scan_results, scan_date, scan_metadata = load_latest_scan_results()
            
        if scan_results is None:
            # Final fallback
            scan_results = {
                "RELIANCE.NS": {},
                "TCS.NS": {},
                "HDFCBANK.NS": {}
            }
            scan_date = "No scan data available"
        
        # Run fresh monthly analysis for each stock
        updated_results = {}
        total_analyzed = 0
        candidates_found = 0
        
        for ticker in scan_results.keys():
            try:
                # Fetch monthly data and analyze
                df = fetch_monthly_ohlcv(ticker, months=32)
                if df is not None and len(df) >= 32:
                    analysis_result = analyze_monthly(df, ticker)
                    
                    # Create result structure compatible with template
                    updated_results[ticker] = {
                        "symbol": ticker,
                        "status": analysis_result.get("status", "Error"),
                        "analysis": analysis_result,
                        "timestamp": datetime.now().isoformat(),
                        "data_period": f"{len(df)} months"
                    }
                    
                    if analysis_result.get("is_candidate", False):
                        candidates_found += 1
                else:
                    # Keep original data if monthly analysis fails
                    updated_results[ticker] = scan_results[ticker]
                
                total_analyzed += 1
                
            except Exception as e:
                print(f"Error analyzing {ticker}: {e}")
                # Keep original data if analysis fails
                updated_results[ticker] = scan_results[ticker]
        
        # Update metadata
        updated_metadata = {
            "total_companies": total_analyzed,
            "candidates_found": candidates_found,
            "success_rate": round((candidates_found / total_analyzed * 100), 1) if total_analyzed > 0 else 0,
            "analysis_type": "Fresh Monthly Analysis",
            "timestamp": datetime.now().isoformat()
        }
        
        # Get list of all available scans for the dropdown
        all_scans = get_all_scan_files()
        
        return render_template("results.html", 
                             results=updated_results, 
                             scan_date=scan_date,
                             scan_metadata=updated_metadata,
                             all_scans=all_scans)
                             
    except Exception as e:
        return f"Error loading results: {str(e)}", 500

@app.route("/chart/<ticker>")
def chart(ticker):
    # Try to load from new system first
    scan_results, _, _ = load_latest_scan_results()
    
    if scan_results is None:
        # Fallback to old system
        file = get_latest_results_file()
        if not file:
            return f"No scan results found", 404
        
        with open(file, "r") as f:
            scan_results = json.load(f).get("companies", {})
    
    if ticker not in scan_results:
        return f"No data for {ticker}", 404

    # Handle both old and new scan formats
    ticker_data = scan_results[ticker]
    ohlc_data = ticker_data.get("ohlc_data") or ticker_data.get("ohlc", [])
    
    if not ohlc_data:
        return f"No OHLC data for {ticker}", 404
        
    df = pd.DataFrame(ohlc_data)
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
    if "SMA20" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["SMA20"], mode="lines", name="SMA20"))
    if "UpperBB20" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["UpperBB20"], mode="lines", name="Upper BB20", line=dict(dash="dash")))
    if "LowerBB20" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["LowerBB20"], mode="lines", name="Lower BB20", line=dict(dash="dash")))

    fig.update_layout(template="plotly_white", xaxis_rangeslider_visible=True)
    chart_html = pio.to_html(fig, full_html=False, include_plotlyjs="cdn")
    return render_template("chart.html", chart_html=chart_html, ticker=ticker)

@app.route("/scan_chart/<filename>/<ticker>")
def historical_chart(filename, ticker):
    """Show chart for a specific ticker from a historical scan"""
    scan_results, _, _ = load_specific_scan_results(filename)
    
    if scan_results is None:
        return f"Could not load scan results from {filename}", 404
    
    if ticker not in scan_results:
        return f"No data for {ticker} in scan {filename}", 404

    # Handle both old and new scan formats
    ticker_data = scan_results[ticker]
    ohlc_data = ticker_data.get("ohlc_data") or ticker_data.get("ohlc", [])
    
    if not ohlc_data:
        return f"No OHLC data for {ticker}", 404
        
    df = pd.DataFrame(ohlc_data)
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
    if "SMA20" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["SMA20"], mode="lines", name="SMA20"))
    if "UpperBB20" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["UpperBB20"], mode="lines", name="Upper BB20", line=dict(dash="dash")))
    if "LowerBB20" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["LowerBB20"], mode="lines", name="Lower BB20", line=dict(dash="dash")))

    fig.update_layout(template="plotly_white", xaxis_rangeslider_visible=True)
    chart_html = pio.to_html(fig, full_html=False, include_plotlyjs="cdn")
    return render_template("chart.html", chart_html=chart_html, ticker=ticker, scan_filename=filename)

@app.route("/progress")
def progress_status():
    return jsonify(progress)

@app.route("/analysis/<ticker>")
def analysis_detail(ticker):
    """Show detailed analysis for a specific ticker using monthly data"""
    try:
        # Fetch 32 months of monthly OHLCV data
        df = fetch_monthly_ohlcv(ticker, months=32)
        
        if df is None or df.empty:
            return render_template("analysis_detail.html", 
                                 ticker=ticker, 
                                 data={
                                     "symbol": ticker,
                                     "analysis": {
                                         "status": "No monthly data available ❌",
                                         "error": "Yahoo Finance may not have sufficient monthly data for this NSE stock"
                                     }
                                 })
        
        # Run monthly analysis
        analysis_result = analyze_monthly(df, ticker)
        
        # Create ticker data structure compatible with template
        ticker_data = {
            "symbol": ticker,
            "analysis": analysis_result,
            "timestamp": datetime.now().isoformat(),
            "data_period": f"{len(df)} months",
            "status": "Candidate ✅" if analysis_result.get("is_candidate", False) else "Not a candidate ❌"
        }
        
        return render_template("analysis_detail.html", 
                             ticker=ticker, 
                             data=ticker_data)
                             
    except Exception as e:
        return render_template("analysis_detail.html", 
                             ticker=ticker, 
                             data={
                                 "symbol": ticker,
                                 "analysis": {
                                     "status": f"Error analyzing {ticker}: {str(e)} ❌",
                                     "error": str(e)
                                 }
                             })

@app.route("/scan_analysis/<filename>/<ticker>")
def historical_analysis_detail(filename, ticker):
    """Show detailed analysis for a specific ticker from a historical scan"""
    scan_results, _, _ = load_specific_scan_results(filename)
    
    if scan_results is None:
        return f"Could not load scan results from {filename}", 404
    
    if ticker not in scan_results:
        return f"No data for {ticker} in scan {filename}", 404
    
    ticker_data = scan_results[ticker]
    return render_template("analysis_detail.html", 
                         ticker=ticker, 
                         data=ticker_data,
                         scan_filename=filename)

@app.route("/scan_history")
def scan_history():
    """Show list of all previous scans from Supabase and local files"""
    # Get scans from Supabase
    supabase_scans = get_scan_history()
    
    # Get local scans as fallback
    local_scans = get_all_scan_files()
    
    return render_template("scan_history.html", 
                         supabase_scans=supabase_scans, 
                         local_scans=local_scans)

@app.route("/load_scan/<filename>")
def load_scan(filename):
    """Load a specific scan result"""
    scan_results, scan_date, scan_metadata = load_specific_scan_results(filename)
    
    if scan_results is None:
        return f"Could not load scan results from {filename}", 404
    
    # Get list of all available scans for the dropdown
    all_scans = get_all_scan_files()
    
    return render_template("results.html", 
                         results=scan_results, 
                         scan_date=scan_date,
                         scan_metadata=scan_metadata,
                         all_scans=all_scans,
                         current_scan=filename)

@app.route("/api/scan_summary/<filename>")
def scan_summary_api(filename):
    """Get summary information for a specific scan (API endpoint)"""
    scan_file_path = os.path.join(SCAN_RESULTS_DIR, filename)
    
    if not os.path.exists(scan_file_path):
        return jsonify({"error": "Scan file not found"}), 404
    
    try:
        with open(scan_file_path, "r") as f:
            scan_data = json.load(f)
        
        return jsonify({
            "metadata": scan_data.get("scan_metadata", {}),
            "summary_stats": scan_data.get("summary_stats", {}),
            "company_count": len(scan_data.get("companies", {}))
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/conditions_info")
def conditions_info():
    """Show explanation of what conditions 1 and 2 mean"""
    return render_template("conditions_info.html")

@app.route("/refresh_tickers")
def refresh_tickers():
    """Refresh the Nifty 500 tickers data"""
    try:
        from utils.tickers import refresh_tickers as fetch_tickers
        fetch_tickers()
        return redirect(url_for("select"))
            
    except Exception as e:
        return f"Error refreshing tickers: {str(e)}", 500

# -------------------------------
# Enhanced API Routes
# -------------------------------

@app.route("/api/scan_summary/<filename>")
def get_scan_summary(filename):
    """Get summary statistics for a specific scan"""
    try:
        scan_path = os.path.join(SCAN_RESULTS_DIR, filename)
        if not os.path.exists(scan_path):
            return jsonify({"error": "Scan file not found"}), 404
        
        with open(scan_path, "r") as f:
            scan_data = json.load(f)
        
        # Return summary data
        summary = {
            "filename": filename,
            "metadata": scan_data.get("scan_metadata", {}),
            "summary_stats": scan_data.get("summary_stats", {}),
            "total_companies": len(scan_data.get("companies", {}))
        }
        
        return jsonify(summary)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/comprehensive_analysis/<ticker>")
def get_comprehensive_analysis(ticker):
    """Get comprehensive analysis for a specific ticker from latest scan"""
    try:
        latest_path = os.path.join(SCAN_RESULTS_DIR, "latest_scan.json")
        if not os.path.exists(latest_path):
            return jsonify({"error": "No scan data available"}), 404
        
        with open(latest_path, "r") as f:
            scan_data = json.load(f)
        
        companies = scan_data.get("companies", {})
        if ticker not in companies:
            return jsonify({"error": "Ticker not found in latest scan"}), 404
        
        return jsonify(companies[ticker])
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/scan_list")
def get_scan_list():
    """Get list of all available scans with metadata"""
    try:
        scans = []
        if os.path.exists(SCAN_RESULTS_DIR):
            for filename in sorted(os.listdir(SCAN_RESULTS_DIR), reverse=True):
                if filename.startswith("scan_") and filename.endswith(".json"):
                    scan_path = os.path.join(SCAN_RESULTS_DIR, filename)
                    try:
                        with open(scan_path, "r") as f:
                            scan_data = json.load(f)
                        
                        scan_info = {
                            "filename": filename,
                            "metadata": scan_data.get("scan_metadata", {}),
                            "summary_stats": scan_data.get("summary_stats", {}),
                            "file_size": os.path.getsize(scan_path)
                        }
                        scans.append(scan_info)
                    except:
                        continue  # Skip corrupted files
        
        return jsonify({"scans": scans})
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/health")
def health_check():
    """Health check endpoint for deployment monitoring"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "service": "eekvul"
    })

@app.route("/api/status")
def api_status():
    """API status endpoint"""
    return jsonify({
        "api_status": "operational",
        "features": {
            "stock_scanning": True,
            "technical_analysis": True,
            "data_visualization": True,
            "historical_data": True
        },
        "data_sources": ["yfinance"],
        "supported_indices": ["Nifty 500"]
    })

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_ENV") == "development"
    app.run(debug=debug_mode, host="0.0.0.0", port=port)
