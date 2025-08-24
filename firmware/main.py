"""
Badger Dashboard - Main Application
A clean, modular dashboard system for Badger2040W
"""

import badger2040
import network
import time
import machine
import gc

# Core imports
from data_fetcher import DataFetcher
from core.app_manager import AppManager
from core.button_handler import ButtonHandler
from config import get_app_classes, get_device_config

# WiFi config
from WIFI_CONFIG import SSID, PSK


class BadgerDashboard:
    """Main dashboard application."""

    def __init__(self):
        print("Initializing Badger Dashboard...")

        # Core components
        self.badger = badger2040.Badger2040()
        self.data_fetcher = DataFetcher()
        self.app_manager = AppManager()
        self.button_handler = ButtonHandler(self.badger)

        # State management
        self.wifi_connected = False
        self.last_button_press = time.time()
        self.last_update_check = time.time()
        self.loop_count = 0

        # Configuration
        self.update_interval = get_device_config("update_interval", 3600)

        # Initialize apps
        self._initialize_apps()

    def _initialize_apps(self) -> None:
        """Initialize and register all configured apps."""
        print("Loading apps...")
        app_classes = get_app_classes()

        for app_class in app_classes:
            try:
                app_instance = app_class()
                self.app_manager.register_app(app_instance)
            except Exception as e:
                print(f"Failed to initialize {app_class.__name__}: {e}")

        print(
            f"Loaded {self.app_manager.get_app_count()} apps: {self.app_manager.get_app_names()}"
        )

    def connect_wifi(self) -> bool:
        """Connect to WiFi network."""
        if self.wifi_connected:
            return True

        self.display.draw_connecting_screen()

        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)

        if wlan.isconnected():
            self.wifi_connected = True
            print(f"Already connected: {wlan.ifconfig()[0]}")
            return True

        print(f"Connecting to {SSID}...")
        wlan.connect(SSID, PSK)

        # Wait for connection with timeout
        timeout = get_device_config("connection_timeout", 20)
        while timeout > 0:
            if wlan.isconnected():
                self.wifi_connected = True
                ip = wlan.ifconfig()[0]
                print(f"Connected! IP: {ip}")
                return True

            timeout -= 1
            time.sleep(1)
            print(".", end="")

        print(f"\nWiFi connection failed")
        self._draw_error_screen("WiFi connection failed")
        return False

    def update_display(self) -> None:
        """Update the display with current app."""
        current_app = self.app_manager.get_current_app()
        if current_app:
            print(
                f"Rendering app: {current_app.get_name()} (Page {current_app.get_current_page() + 1}/{current_app.get_total_pages()})"
            )
            self.app_manager.render_current_app(self.badger)
        else:
            self._draw_error_screen("No apps available")

    def check_buttons_brief(self) -> bool:
        """Briefly check if any buttons are pressed."""
        # Check buttons directly using the badger instance
        try:
            return (
                self.badger.pressed(badger2040.BUTTON_A)
                or self.badger.pressed(badger2040.BUTTON_B)
                or self.badger.pressed(badger2040.BUTTON_C)
                or self.badger.pressed(15)  # UP button
                or self.badger.pressed(11)
            )  # DOWN button
        except Exception as e:
            print(f"Button check error: {e}")
            return False

    def handle_button_interaction(self) -> None:
        """Handle button press and update display."""
        action = self.button_handler.handle_navigation_buttons(self.app_manager)

        if action == "refresh":
            print("🔄 Manual refresh requested")
            self._draw_updating_screen()

            # Reconnect WiFi if needed
            if not self.wifi_connected:
                self.connect_wifi()

            if self.wifi_connected:
                if self.data_fetcher.update_data(force=True):
                    self.app_manager.update_app_data(self.data_fetcher)
                    print("✅ Manual update successful")
                else:
                    print("❌ Manual update failed")

        # Always update display after button press
        self.update_display()
        self.last_button_press = time.time()

    def stay_awake_briefly(self) -> None:
        """Stay awake for a few seconds after button press."""
        print("Staying awake for user interaction...")
        start_time = time.time()

        while (time.time() - start_time) < 5:  # Stay awake for 5 seconds
            if self.check_buttons_brief():
                self.handle_button_interaction()
                start_time = time.time()  # Reset timer on new button press
            time.sleep(0.1)

    def enter_power_save_mode(self) -> None:
        """Enter Badger2040W's ultra-low power halt mode."""
        current_time = time.time()
        time_since_last_update = current_time - self.data_fetcher.last_update

        # Check if we need to wake up soon for hourly update
        time_until_next_update = self.update_interval - time_since_last_update

        if time_until_next_update <= 300:  # If less than 5 minutes until next update
            print(
                f"⏰ Next update in {time_until_next_update / 60:.1f} minutes - staying awake"
            )
            time.sleep(time_until_next_update)
            return

        print("💤 Entering ultra-low power mode - press any button to wake")
        print("🔋 Device will wake automatically for hourly data update")

        # Use Badger2040W's built-in halt() function for maximum power savings
        # This turns off the 3.3V regulator and waits for button press
        # Power consumption drops to ~10µA in this mode!
        self.badger.halt()

    def show_loading_screen(self) -> None:
        """Show brief loading screen."""
        self.badger.set_pen(15)  # White background
        self.badger.clear()
        self.badger.set_pen(0)  # Black text
        self.badger.set_font("bitmap8")
        self.badger.text("BADGER RUNNING", 60, 50, scale=2)
        self.badger.text("Loading data...", 80, 80, scale=1)
        self.badger.update()

    def _draw_error_screen(self, message):
        """Draw error message."""
        self.badger.set_pen(15)  # White background
        self.badger.clear()
        self.badger.set_pen(0)  # Black text
        self.badger.text("ERROR", 5, 5, scale=2)
        self.badger.line(0, 25, 296, 25)
        self.badger.text(message, 5, 50, scale=1)
        self.badger.text("Press C to retry", 5, 70, scale=1)
        self.badger.update()

    def _draw_updating_screen(self):
        """Draw updating screen."""
        self.badger.set_pen(15)  # White background
        self.badger.clear()
        self.badger.set_pen(0)  # Black text
        self.badger.text("Updating...", 100, 60, scale=2)
        self.badger.update()

    def run(self) -> None:
        """Main application loop with power-efficient operation."""
        print("Starting Badger Running Dashboard...")

        # Brief loading screen
        self.show_loading_screen()

        # Connect to WiFi
        if not self.connect_wifi():
            print("Running in offline mode")
            self._draw_error_screen("No WiFi - Press C to retry")
            return

        # Initial data fetch and app setup
        print("Fetching initial running data...")
        if self.data_fetcher.update_data(force=True):
            self.app_manager.update_app_data(self.data_fetcher)
            print("✅ Data loaded successfully")
        else:
            print("❌ Failed to load initial data")
            self._draw_error_screen("Failed to load data")
            time.sleep(3)

        # Show running app directly
        self.update_display()
        print("Dashboard ready - entering power-save mode")

        # Main loop with power management
        while True:
            try:
                # Check if it's time for scheduled update
                current_time = time.time()
                time_since_last_update = current_time - self.data_fetcher.last_update

                if time_since_last_update >= self.update_interval:
                    print("⏰ Time for scheduled data update")
                    if not self.wifi_connected:
                        self.connect_wifi()

                    if self.wifi_connected:
                        if self.data_fetcher.update_data(force=True):
                            self.app_manager.update_app_data(self.data_fetcher)
                            self.update_display()
                            print("✅ Scheduled update successful")
                        else:
                            print("❌ Scheduled update failed")

                # Check for button presses
                button_pressed = self.check_buttons_brief()

                if button_pressed:
                    # Handle button interaction
                    self.handle_button_interaction()
                    # Stay awake for a few seconds after button press
                    self.stay_awake_briefly()
                else:
                    # Enter ultra-low power mode until button press
                    self.enter_power_save_mode()

            except KeyboardInterrupt:
                print("\nShutting down dashboard...")
                break
            except Exception as e:
                print(f"Error in main loop: {e}")
                self.display.draw_error_screen(f"Error: {str(e)[:20]}")
                time.sleep(5)


# Entry point
if __name__ == "__main__":
    dashboard = BadgerDashboard()
    dashboard.run()
