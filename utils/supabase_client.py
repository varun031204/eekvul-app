from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_KEY, COMPANIES_TABLE
from datetime import datetime
import json

# Initialize Supabase client
supabase: Client = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception as e:
        print(f"Failed to initialize Supabase: {e}")
        supabase = None

def fetch_companies():
    """Fetch all companies from Supabase"""
    if not supabase:
        return []
    try:
        response = supabase.table(COMPANIES_TABLE).select("symbol").execute()
        return [row['symbol'] for row in response.data]
    except Exception as e:
        print(f"Error fetching companies: {e}")
        return []

def get_company_details(symbol):
    """Get detailed company information"""
    try:
        response = supabase.table(COMPANIES_TABLE).select("*").eq("symbol", symbol).execute()
        return response.data[0] if response.data else None
    except Exception as e:
        print(f"Error fetching company details: {e}")
        return None

def save_scan_to_supabase(scan_results, selected_tickers):
    """Save scan results to Supabase with real-time updates"""
    try:
        # Create scan record
        scan_data = {
            'scan_date': datetime.now().isoformat(),
            'total_companies': len(scan_results),
            'selected_tickers': selected_tickers,
            'results': json.dumps(scan_results),
            'status': 'completed',
            'scan_type': 'technical_analysis',
            'created_by': 'system'
        }
        
        response = supabase.table('scans').insert(scan_data).execute()
        scan_id = response.data[0]['id'] if response.data else None
        
        # Save individual company results
        if scan_id:
            company_results = []
            for ticker, result in scan_results.items():
                company_data = {
                    'scan_id': scan_id,
                    'symbol': ticker,
                    'status': result.get('status', 'unknown'),
                    'analysis_data': json.dumps(result.get('analysis', {})),
                    'is_candidate': 'Candidate' in result.get('status', ''),
                    'created_at': datetime.now().isoformat()
                }
                company_results.append(company_data)
            
            # Batch insert company results
            if company_results:
                supabase.table('scan_results').insert(company_results).execute()
        
        return scan_id
    except Exception as e:
        print(f"Error saving scan: {e}")
        return None

def start_scan_in_supabase(selected_tickers, user_id='system'):
    """Start a new scan and track progress in Supabase"""
    try:
        scan_data = {
            'scan_date': datetime.now().isoformat(),
            'total_companies': len(selected_tickers),
            'selected_tickers': selected_tickers,
            'status': 'running',
            'progress': 0,
            'scan_type': 'technical_analysis',
            'created_by': user_id
        }
        
        response = supabase.table('scans').insert(scan_data).execute()
        return response.data[0]['id'] if response.data else None
    except Exception as e:
        print(f"Error starting scan: {e}")
        return None

def update_scan_progress(scan_id, progress, current_ticker=None):
    """Update scan progress in real-time"""
    try:
        update_data = {
            'progress': progress,
            'updated_at': datetime.now().isoformat()
        }
        
        if current_ticker:
            update_data['current_ticker'] = current_ticker
            
        supabase.table('scans').update(update_data).eq('id', scan_id).execute()
        return True
    except Exception as e:
        print(f"Error updating progress: {e}")
        return False

def complete_scan_in_supabase(scan_id, scan_results):
    """Mark scan as completed and save final results"""
    try:
        # Update scan status
        supabase.table('scans').update({
            'status': 'completed',
            'progress': 100,
            'results': json.dumps(scan_results),
            'completed_at': datetime.now().isoformat()
        }).eq('id', scan_id).execute()
        
        return True
    except Exception as e:
        print(f"Error completing scan: {e}")
        return False

def get_scan_history():
    """Get scan history from Supabase"""
    try:
        response = supabase.table('scans').select('*').order('scan_date', desc=True).execute()
        return response.data
    except Exception as e:
        print(f"Error fetching scan history: {e}")
        return []

def get_scan_by_id(scan_id):
    """Get specific scan by ID"""
    try:
        response = supabase.table('scans').select('*').eq('id', scan_id).execute()
        if response.data:
            scan = response.data[0]
            scan['results'] = json.loads(scan['results'])
            return scan
        return None
    except Exception as e:
        print(f"Error fetching scan: {e}")
        return None