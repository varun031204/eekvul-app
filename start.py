#!/usr/bin/env python3
"""
Startup script for Eekvul application
Handles both development and production environments
"""

import os
import sys
from app import app

def main():
    # Get environment variables
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV") == "development"
    host = os.environ.get("HOST", "0.0.0.0")
    
    print(f"Starting Eekvul application...")
    print(f"Environment: {'Development' if debug else 'Production'}")
    print(f"Host: {host}")
    print(f"Port: {port}")
    print(f"Debug: {debug}")
    
    # Run the application
    app.run(debug=debug, host=host, port=port)

if __name__ == "__main__":
    main()