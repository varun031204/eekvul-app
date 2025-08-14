-- Enhanced Supabase schema for real-time scan tracking

-- Companies table (existing)
CREATE TABLE IF NOT EXISTS companies (
  id SERIAL PRIMARY KEY,
  symbol VARCHAR(20) UNIQUE NOT NULL,
  name VARCHAR(255),
  sector VARCHAR(100),
  market_cap BIGINT,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- Enhanced scans table with real-time tracking
CREATE TABLE IF NOT EXISTS scans (
  id SERIAL PRIMARY KEY,
  scan_date TIMESTAMP NOT NULL,
  total_companies INTEGER NOT NULL,
  selected_tickers TEXT[],
  results JSONB,
  status VARCHAR(20) DEFAULT 'pending', -- pending, running, completed, failed
  progress INTEGER DEFAULT 0, -- 0-100
  current_ticker VARCHAR(20),
  scan_type VARCHAR(50) DEFAULT 'technical_analysis',
  created_by VARCHAR(100) DEFAULT 'system',
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  completed_at TIMESTAMP
);

-- Individual scan results table
CREATE TABLE IF NOT EXISTS scan_results (
  id SERIAL PRIMARY KEY,
  scan_id INTEGER REFERENCES scans(id) ON DELETE CASCADE,
  symbol VARCHAR(20) NOT NULL,
  status VARCHAR(100),
  analysis_data JSONB,
  is_candidate BOOLEAN DEFAULT FALSE,
  score DECIMAL(5,2),
  created_at TIMESTAMP DEFAULT NOW()
);

-- Real-time scan progress tracking
CREATE TABLE IF NOT EXISTS scan_progress (
  id SERIAL PRIMARY KEY,
  scan_id INTEGER REFERENCES scans(id) ON DELETE CASCADE,
  ticker VARCHAR(20),
  status VARCHAR(50), -- processing, completed, error
  progress_percent INTEGER,
  message TEXT,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Indexes for better performance
CREATE INDEX IF NOT EXISTS idx_scans_date ON scans(scan_date DESC);
CREATE INDEX IF NOT EXISTS idx_scans_status ON scans(status);
CREATE INDEX IF NOT EXISTS idx_scan_results_scan_id ON scan_results(scan_id);
CREATE INDEX IF NOT EXISTS idx_scan_results_candidate ON scan_results(is_candidate);
CREATE INDEX IF NOT EXISTS idx_scan_progress_scan_id ON scan_progress(scan_id);
CREATE INDEX IF NOT EXISTS idx_companies_symbol ON companies(symbol);

-- Sample data
INSERT INTO companies (symbol, name, sector) VALUES 
('RELIANCE.NS', 'Reliance Industries', 'Energy'),
('TCS.NS', 'Tata Consultancy Services', 'IT'),
('HDFCBANK.NS', 'HDFC Bank', 'Banking'),
('INFY.NS', 'Infosys', 'IT'),
('ICICIBANK.NS', 'ICICI Bank', 'Banking'),
('HINDUNILVR.NS', 'Hindustan Unilever', 'FMCG'),
('ITC.NS', 'ITC Limited', 'FMCG'),
('KOTAKBANK.NS', 'Kotak Mahindra Bank', 'Banking'),
('LT.NS', 'Larsen & Toubro', 'Construction'),
('BHARTIARTL.NS', 'Bharti Airtel', 'Telecom')
ON CONFLICT (symbol) DO NOTHING;

-- Enable Row Level Security (optional)
-- ALTER TABLE scans ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE scan_results ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE scan_progress ENABLE ROW LEVEL SECURITY;