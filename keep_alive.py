import requests
import time
import os

def ping_app():
    """Ping the app every 14 minutes to prevent sleep"""
    url = os.environ.get('APP_URL', 'https://eekvul.dirmacs.com')
    
    while True:
        try:
            response = requests.get(f"{url}/health", timeout=30)
            print(f"Ping successful: {response.status_code}")
        except Exception as e:
            print(f"Ping failed: {e}")
        
        # Sleep for 14 minutes (840 seconds)
        time.sleep(840)

if __name__ == "__main__":
    ping_app()