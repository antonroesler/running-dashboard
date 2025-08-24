"""
Running app for Badger Dashboard.
Displays running statistics and weekly distance charts.
"""

from core.base_app import BaseApp
from WIFI_CONFIG import GARMIN_API_URL


class RunningApp(BaseApp):
    """Running statistics application."""

    def __init__(self):
        BaseApp.__init__(self, "Running", GARMIN_API_URL)

    def update_page_count(self):
        """Update page count based on available data."""
        if self.data:
            # Page 1: Current week + chart
            # Page 2: Detailed stats (future)
            self.total_pages = 1
        else:
            self.total_pages = 1

    def render(self, badger):
        """Render the running app."""
        if not self.has_data():
            self._draw_error_screen(badger, "No running data")
            return

        if self.current_page == 0:
            self._render_overview_page(badger)
        # Future: add more pages

    def _render_overview_page(self, badger) -> None:
        """Render the main overview page."""
        # Clear display
        badger.set_pen(15)  # White background
        badger.clear()
        badger.set_pen(0)  # Black text
        badger.set_font("bitmap8")

        # Header with German day and time
        last_update = self.data.get("last_updated", "")
        header_status = self._format_german_datetime(last_update)

        # Draw header
        badger.text("RUNNING", 5, 5, scale=2)
        if header_status:
            text_width = len(header_status) * 6  # Approximate width
            badger.text(header_status, 296 - text_width - 5, 5, scale=1)
        badger.line(0, 25, 296, 25)

        # Current week stats
        current = self.data.get("current_week", {})
        if current:
            y_pos = 35

            week_num = (
                current.get("week", "").split("-W")[1]
                if "-W" in current.get("week", "")
                else "??"
            )
            km_value = current.get("km", 0)
            badger.text(f"Week {week_num}: {km_value:.1f} km", 5, y_pos, scale=1)

            # Show "Reduced Week" in top right if applicable
            is_reduced = current.get("is_reduced", False)
            if is_reduced:
                badger.text("Reduced Week", 200, y_pos, scale=1)

            # Progress bar for weekly goal
            self._draw_progress_bar(badger, current, y_pos + 15)

            target = current.get("target", 0)
            progress = current.get("progress", 0)
            long_run = current.get("long_run", 0)
            badger.text(
                f"Target: {target:.1f} km ({progress * 100:.0f}%)",
                5,
                y_pos + 25,
                scale=1,
            )
            # Long run on the same row as target, floating right
            badger.text(f"Long: {long_run} km", 200, y_pos + 25, scale=1)

        # 6-week chart - using more vertical space
        weekly_data = self.data.get("weekly_distance", [])
        if weekly_data:
            self._draw_distance_chart(badger, weekly_data, 70)

        badger.update()

    def _format_german_datetime(self, iso_datetime_str) -> str:
        """Format datetime to German day name and hour (e.g. 'Mo 14')."""
        if not iso_datetime_str:
            return ""

        try:
            # Parse ISO datetime: "2025-08-24T10:42:59Z"
            import time

            # Remove 'Z' and parse
            dt_str = iso_datetime_str.replace("Z", "")
            # Parse ISO format: YYYY-MM-DDTHH:MM:SS
            dt_parts = dt_str.split("T")
            date_parts = dt_parts[0].split("-")
            time_parts = dt_parts[1].split(":")

            year = int(date_parts[0])
            month = int(date_parts[1])
            day = int(date_parts[2])
            hour = int(time_parts[0])

            # Create time tuple for weekday calculation
            # Note: MicroPython time.mktime expects (year, month, day, hour, minute, second, weekday, yearday)
            # But we only need weekday, so we'll calculate it manually

            # Simple weekday calculation (0=Monday, 6=Sunday)
            # Using Doomsday algorithm simplified
            weekday = self._calculate_weekday(year, month, day)

            # German day names (Mo, Di, Mi, Do, Fr, Sa, So)
            german_days = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
            day_name = german_days[weekday]

            return f"{day_name} {hour:02d}"

        except Exception as e:
            print(f"Date parsing error: {e}")
            return iso_datetime_str[-8:-3] if iso_datetime_str else ""

    def _calculate_weekday(self, year, month, day):
        """Calculate weekday (0=Monday, 6=Sunday) using simple algorithm."""
        # Simplified weekday calculation
        if month < 3:
            month += 12
            year -= 1

        k = year % 100
        j = year // 100

        h = (day + ((13 * (month + 1)) // 5) + k + (k // 4) + (j // 4) - 2 * j) % 7

        # Convert to Monday=0 format
        return (h + 5) % 7

    def _draw_progress_bar(self, badger, current_data, y_pos) -> None:
        """Draw progress bar for weekly goal."""
        progress = current_data.get("progress", 0)
        bar_width = int(200 * min(progress, 1.0))

        # Draw filled progress bar
        badger.rectangle(5, y_pos, bar_width, 6)

        # Draw progress bar outline
        badger.line(5, y_pos, 205, y_pos)  # Top
        badger.line(5, y_pos + 6, 205, y_pos + 6)  # Bottom
        badger.line(5, y_pos, 5, y_pos + 6)  # Left
        badger.line(205, y_pos, 205, y_pos + 6)  # Right

    def _draw_distance_chart(self, badger, weekly_data, y_start) -> None:
        """Draw weekly distance chart."""
        if not weekly_data:
            return

        # Chart dimensions - using more vertical space
        chart_x = 10
        chart_width = 270
        chart_height = 45
        bar_width = chart_width // len(weekly_data) - 2

        # Find max value for scaling
        max_km = max(week.get("km", 0) for week in weekly_data)
        if max_km == 0:
            return

        # Draw bars with km labels
        for i, week_data in enumerate(weekly_data):
            km = week_data.get("km", 0)
            bar_height = int((km / max_km) * chart_height)

            x_pos = chart_x + i * (bar_width + 2)
            y_pos = y_start + chart_height - bar_height

            # Draw bar
            badger.rectangle(x_pos, y_pos, bar_width, bar_height)

            # Show km value under each bar (centered)
            km_text = f"{km:.0f}" if km >= 10 else f"{km:.1f}"
            text_width = len(km_text) * 6  # Approximate text width
            text_x = x_pos + (bar_width - text_width) // 2
            badger.text(km_text, text_x, y_start + chart_height + 2, scale=1)

    def _draw_error_screen(self, badger, message):
        """Draw error message."""
        badger.set_pen(15)  # White background
        badger.clear()
        badger.set_pen(0)  # Black text
        badger.text("ERROR", 5, 5, scale=2)
        badger.line(0, 25, 296, 25)
        badger.text(message, 5, 50, scale=1)
        badger.text("Press C to retry", 5, 70, scale=1)
        badger.update()
