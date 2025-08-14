-- Companies table
CREATE TABLE companies (
  id SERIAL PRIMARY KEY,
  symbol VARCHAR(20) UNIQUE NOT NULL,
  name VARCHAR(255),
  sector VARCHAR(100),
  market_cap BIGINT,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- Scans table
CREATE TABLE scans (
  id SERIAL PRIMARY KEY,
  scan_date TIMESTAMP NOT NULL,
  total_companies INTEGER NOT NULL,
  selected_tickers TEXT[],
  results JSONB NOT NULL,
  status VARCHAR(20) DEFAULT 'completed',
  created_at TIMESTAMP DEFAULT NOW()
);

-- Sample data for companies
INSERT INTO companies (symbol, name, sector) VALUES 
('RELIANCE.NS', 'Reliance Industries', 'Energy'),
('TCS.NS', 'Tata Consultancy Services', 'IT'),
('HDFCBANK.NS', 'HDFC Bank', 'Banking'),
('INFY.NS', 'Infosys', 'IT'),
('ICICIBANK.NS', 'ICICI Bank', 'Banking');

-- Indexes for better performance
CREATE INDEX idx_scans_date ON scans(scan_date DESC);
CREATE INDEX idx_companies_symbol ON companies(symbol);