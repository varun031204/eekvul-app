# Eekvul - Advanced Stock Screening Platform

A sophisticated technical analysis platform for Nifty 500 companies using advanced indicators including SMA20 and Bollinger Bands for data-driven investment decisions.

## Features

- **Technical Analysis**: Advanced indicators including 20-period SMA and Bollinger Bands
- **Nifty 500 Coverage**: Comprehensive screening across all Nifty 500 companies
- **Quantitative Scoring**: Systematic scoring methodology with detailed analysis
- **Interactive Charts**: Real-time candlestick charts with technical indicators
- **Historical Analysis**: Browse and compare previous scan results
- **Modern UI**: Clean, professional interface built with Tailwind CSS

## Quick Start

### Local Development

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd eekvul
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Open your browser**
   ```
   http://localhost:5000
   ```

### Production Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed deployment instructions.

## Technology Stack

- **Backend**: Flask (Python)
- **Frontend**: HTML, Tailwind CSS, JavaScript
- **Data**: yfinance, pandas, numpy
- **Charts**: Plotly.js
- **Deployment**: Gunicorn, Render

## API Endpoints

- `GET /` - Home page
- `GET /select` - Company selection page
- `POST /scan` - Start new scan
- `GET /results` - View scan results
- `GET /health` - Health check
- `GET /api/status` - API status

## Project Structure

```
eekvul/
├── app.py              # Main Flask application
├── requirements.txt    # Python dependencies
├── render.yaml        # Render deployment config
├── gunicorn.conf.py   # Gunicorn configuration
├── templates/         # HTML templates
├── static/           # CSS and static files
├── utils/            # Utility modules
├── data/             # Data storage
└── scan_results/     # Scan results storage
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is developed by Dirmacs.

## Support

For issues and questions, please create an issue in the repository.