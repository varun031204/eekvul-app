-- Create companies table
CREATE TABLE companies (
  id SERIAL PRIMARY KEY,
  symbol VARCHAR(20) UNIQUE NOT NULL,
  name VARCHAR(255),
  sector VARCHAR(100),
  created_at TIMESTAMP DEFAULT NOW()
);

-- Create scans table
CREATE TABLE scans (
  id SERIAL PRIMARY KEY,
  scan_date TIMESTAMP NOT NULL,
  total_companies INTEGER NOT NULL,
  selected_tickers TEXT[],
  results JSONB,
  status VARCHAR(20) DEFAULT 'completed',
  progress INTEGER DEFAULT 100,
  current_ticker VARCHAR(20),
  created_at TIMESTAMP DEFAULT NOW()
);

-- Create scan_results table
CREATE TABLE scan_results (
  id SERIAL PRIMARY KEY,
  scan_id INTEGER REFERENCES scans(id) ON DELETE CASCADE,
  symbol VARCHAR(20) NOT NULL,
  status VARCHAR(100),
  analysis_data JSONB,
  is_candidate BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Insert sample companies
INSERT INTO companies (symbol, name, sector) VALUES 
('RELIANCE.NS', 'Reliance Industries', 'Energy'),
('TCS.NS', 'Tata Consultancy Services', 'IT'),
('HDFCBANK.NS', 'HDFC Bank', 'Banking'),
('INFY.NS', 'Infosys', 'IT'),
('ICICIBANK.NS', 'ICICI Bank', 'Banking');

-- Create indexes
CREATE INDEX idx_scans_date ON scans(scan_date DESC);
CREATE INDEX idx_scan_results_scan_id ON scan_results(scan_id);