"""
Base application class for Badger Dashboard apps.
All apps should inherit from this class.
"""


class BaseApp:
    """Base class for all dashboard applications."""

    def __init__(self, name, data_source=None):
        self.name = name
        self.data_source = data_source
        self.current_page = 0
        self.total_pages = 1
        self.data = None
        self.last_update = 0

    def get_name(self):
        """Get the app name."""
        return self.name

    def get_data_source(self):
        """Get the data source URL."""
        return self.data_source

    def set_data(self, data):
        """Set the app data."""
        self.data = data
        self.update_page_count()

    def get_data(self):
        """Get the app data."""
        return self.data

    def has_data(self):
        """Check if app has data."""
        return self.data is not None

    def get_current_page(self):
        """Get current page number."""
        return self.current_page

    def get_total_pages(self):
        """Get total number of pages."""
        return self.total_pages

    def next_page(self):
        """Navigate to next page. Returns True if successful."""
        if self.current_page < self.total_pages - 1:
            self.current_page += 1
            return True
        return False

    def prev_page(self):
        """Navigate to previous page. Returns True if successful."""
        if self.current_page > 0:
            self.current_page -= 1
            return True
        return False

    def reset_page(self):
        """Reset to first page."""
        self.current_page = 0

    def update_page_count(self):
        """Update total page count based on data. Override in subclasses."""
        self.total_pages = 1

    def render(self, display_manager):
        """Render the app on display. Must be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement render method")

    def get_status_line(self):
        """Get status line for display header."""
        if self.total_pages > 1:
            return f"Page {self.current_page + 1}/{self.total_pages}"
        return ""
