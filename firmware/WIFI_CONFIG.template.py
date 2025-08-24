# WiFi Configuration for Badger2040W
# Copy this file to WIFI_CONFIG.py and update with your settings

SSID = "your-wifi-network"
PSK = "your-wifi-password"
COUNTRY = "DE"  # Your country code

# Garmin Running Data API Configuration
# Get this URL from AWS SAM deployment output
GARMIN_API_URL = "https://your-lambda-url.lambda-url.region.on.aws/"
GARMIN_API_KEY = "your-secret-api-key"

# Update interval in seconds (1 hour = 3600)
UPDATE_INTERVAL = 3600

# Power management settings
DEEP_SLEEP_ENABLED = True
LIGHT_SLEEP_TIMEOUT = 300  # 5 minutes
