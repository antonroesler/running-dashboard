import urequests
import ujson
import time
import gc
from WIFI_CONFIG import GARMIN_API_URL, GARMIN_API_KEY


class DataFetcher:
    def __init__(self):
        self.garmin_data = None
        self.last_update = 0
        self.update_interval = 3600  # 1 hour in seconds

    def fetch_json(self, url, timeout=10, headers=None):
        """Fetch JSON data from URL with error handling"""
        try:
            print(f"Fetching: {url}")
            if headers is None:
                headers = {}
            response = urequests.get(url, timeout=timeout, headers=headers)

            if response.status_code == 200:
                data = ujson.loads(response.text)
                response.close()
                return data
            else:
                print(f"HTTP Error: {response.status_code}")
                response.close()
                return None

        except Exception as e:
            print(f"Fetch error: {e}")
            return None

    def fetch_garmin_data(self):
        """Fetch running data from Lambda API"""
        if not GARMIN_API_URL:
            print("GARMIN_API_URL not configured")
            return False
        headers = {"x-api-key": GARMIN_API_KEY}
        data = self.fetch_json(GARMIN_API_URL, headers=headers)
        if data:
            self.garmin_data = data
            print("✅ Garmin data updated")
            return True
        else:
            print("❌ Failed to fetch Garmin data")
            return False

    def update_data(self, force=False):
        """Update Garmin running data if needed"""
        current_time = time.time()

        if force or (current_time - self.last_update) > self.update_interval:
            print("🔄 Updating running data...")

            if self.fetch_garmin_data():
                self.last_update = current_time
                return True
            else:
                print("❌ Failed to fetch running data")
                return False
        else:
            remaining = self.update_interval - (current_time - self.last_update)
            print(f"⏰ Next update in {remaining // 60:.0f} minutes")
            return True

    def get_garmin_data(self):
        """Get cached Garmin data"""
        return self.garmin_data

    def has_data(self):
        """Check if we have running data"""
        return self.garmin_data is not None

    def get_last_update_str(self):
        """Get human readable last update time"""
        if self.last_update == 0:
            return "Never"

        elapsed = time.time() - self.last_update
        if elapsed < 60:
            return f"{elapsed:.0f}s ago"
        elif elapsed < 3600:
            return f"{elapsed // 60:.0f}m ago"
        else:
            return f"{elapsed // 3600:.1f}h ago"
