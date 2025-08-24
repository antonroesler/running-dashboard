"""
Configuration for Badger Dashboard IoT Device.
Defines which apps to include and system settings.
"""

# App Configuration
# Add or remove apps here to customize your dashboard
ENABLED_APPS = [
    "apps.running_app.RunningApp",
    # Future apps can be added here:
    # 'apps.weather_app.WeatherApp',
    # 'apps.calendar_app.CalendarApp',
    # 'apps.crypto_app.CryptoApp',
]

# IoT Device Configuration
DEVICE_CONFIG = {
    "device_id": "badger-001",
    "update_interval": 3600,  # 1 hour in seconds
    "max_retries": 3,
    "connection_timeout": 20,  # WiFi connection timeout in seconds
    "debug_mode": False,
}

# Running Dashboard Configuration - Simplified for single-app use


def get_app_classes():
    """
    Dynamically import and return app classes.
    This allows for easy app management without modifying core code.
    """
    app_classes = []

    for app_path in ENABLED_APPS:
        try:
            # Split module path and class name
            module_path, class_name = app_path.rsplit(".", 1)
            print(f"[CONFIG] Loading {class_name} from {module_path}")

            # Try MicroPython-compatible import
            if module_path == "apps.running_app":
                from apps.running_app import RunningApp

                app_class = RunningApp
            else:
                # Fallback to dynamic import
                module = __import__(module_path)
                parts = module_path.split(".")
                for part in parts[1:]:
                    module = getattr(module, part)
                app_class = getattr(module, class_name)

            app_classes.append(app_class)
            print(f"[CONFIG] Loaded app: {class_name}")

        except Exception as e:
            print(f"[CONFIG] Failed to load app {app_path}: {e}")

    return app_classes


def get_device_config(key, default=None):
    """Get device configuration value."""
    return DEVICE_CONFIG.get(key, default)
