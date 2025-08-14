import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Supabase Configuration
SUPABASE_URL = os.environ.get('SUPABASE_URL')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY')

# Fallback for missing Supabase config
if not SUPABASE_URL or not SUPABASE_KEY:
    print("Warning: Supabase credentials not found. App will run without Supabase.")
    SUPABASE_URL = None
    SUPABASE_KEY = None

# Database table name for companies
COMPANIES_TABLE = 'companies'