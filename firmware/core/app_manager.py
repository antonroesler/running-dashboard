"""
Application manager for Badger Dashboard.
Handles app registration, navigation, and lifecycle.
"""


class AppManager:
    """Manages dashboard applications and navigation."""

    def __init__(self):
        self.apps = []
        self.current_app_index = 0

    def register_app(self, app) -> None:
        """Register a new app."""
        self.apps.append(app)
        print(f"Registered app: {app.get_name()}")

    def get_app_count(self) -> int:
        """Get total number of registered apps."""
        return len(self.apps)

    def get_current_app(self):
        """Get the currently active app."""
        if self.apps:
            return self.apps[self.current_app_index]
        return None

    def get_current_app_index(self) -> int:
        """Get current app index."""
        return self.current_app_index

    def next_app(self) -> bool:
        """Navigate to next app. Returns True if successful."""
        if self.apps and self.current_app_index < len(self.apps) - 1:
            self.current_app_index += 1
            self.get_current_app().reset_page()
            return True
        return False

    def prev_app(self) -> bool:
        """Navigate to previous app. Returns True if successful."""
        if self.apps and self.current_app_index > 0:
            self.current_app_index -= 1
            self.get_current_app().reset_page()
            return True
        return False

    def set_app_by_index(self, index: int) -> bool:
        """Set active app by index. Returns True if successful."""
        if 0 <= index < len(self.apps):
            self.current_app_index = index
            self.get_current_app().reset_page()
            return True
        return False

    def set_app_by_name(self, name: str) -> bool:
        """Set active app by name. Returns True if successful."""
        for i, app in enumerate(self.apps):
            if app.get_name().lower() == name.lower():
                self.current_app_index = i
                self.get_current_app().reset_page()
                return True
        return False

    def get_app_names(self) -> list:
        """Get list of all app names."""
        return [app.get_name() for app in self.apps]

    def update_app_data(self, data_fetcher) -> None:
        """Update data for running app with Garmin data."""
        for app in self.apps:
            # Since we only have the running app now, just set the Garmin data
            if app.get_name().lower() == "running":
                app.set_data(data_fetcher.get_garmin_data())

    def render_current_app(self, badger_instance) -> None:
        """Render the current app."""
        current_app = self.get_current_app()
        if current_app:
            current_app.render(badger_instance)
        else:
            # This shouldn't happen since we always have the running app
            print("ERROR: No apps registered")
