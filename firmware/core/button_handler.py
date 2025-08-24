"""
Button handler for Badger Dashboard.
Manages button mapping and input handling.
"""

import badger2040


class ButtonHandler:
    """Handles button input and mapping."""

    def __init__(self, badger_instance):
        self.badger = badger_instance

        # Initialize button map with known constants
        self.button_map = {
            "A": badger2040.BUTTON_A,
            "B": badger2040.BUTTON_B,
            "C": badger2040.BUTTON_C,
        }

        # Try to add UP/DOWN buttons with error handling
        try:
            # Try different possible constant names
            if hasattr(badger2040, "BUTTON_UP"):
                self.button_map["UP"] = badger2040.BUTTON_UP
            elif hasattr(badger2040, "BUTTON_U"):
                self.button_map["UP"] = badger2040.BUTTON_U
            else:
                # Fallback to direct pin numbers (common for UP button)
                self.button_map["UP"] = 15

            if hasattr(badger2040, "BUTTON_DOWN"):
                self.button_map["DOWN"] = badger2040.BUTTON_DOWN
            elif hasattr(badger2040, "BUTTON_D"):
                self.button_map["DOWN"] = badger2040.BUTTON_D
            else:
                # Fallback to direct pin numbers (common for DOWN button)
                self.button_map["DOWN"] = 11

            print(f"[BUTTONS] Button map: {self.button_map}")

        except Exception as e:
            print(f"[BUTTONS] Error setting up UP/DOWN buttons: {e}")
            # Fallback pin numbers based on common Badger2040 layouts
            self.button_map["UP"] = 15
            self.button_map["DOWN"] = 11

    def get_pressed_buttons(self) -> list:
        """Get list of currently pressed buttons."""
        pressed = []
        for name, button_id in self.button_map.items():
            try:
                if self.badger.pressed(button_id):
                    pressed.append(name)
            except Exception as e:
                print(f"[BUTTONS] Error checking button {name} (pin {button_id}): {e}")
        return pressed

    def is_button_pressed(self, button_name: str) -> bool:
        """Check if a specific button is pressed."""
        if button_name in self.button_map:
            return self.badger.pressed(self.button_map[button_name])
        return False

    def any_button_pressed(self) -> bool:
        """Check if any button is currently pressed."""
        for button_id in self.button_map.values():
            try:
                if self.badger.pressed(button_id):
                    return True
            except Exception as e:
                print(f"[BUTTONS] Error checking button (pin {button_id}): {e}")
        return False

    def wait_for_button_release(self) -> None:
        """Wait for all buttons to be released (debouncing)."""
        import time

        while any(self.badger.pressed(btn) for btn in self.button_map.values()):
            time.sleep(0.05)

    def handle_navigation_buttons(self, app_manager) -> str:
        """
        Handle navigation button presses.
        Returns action taken: 'app_change', 'page_change', 'refresh', or None
        """
        pressed_buttons = self.get_pressed_buttons()

        if not pressed_buttons:
            return None

        action = None
        current_app = app_manager.get_current_app()

        for button in pressed_buttons:
            if button == "A":
                # Quick jump to first app
                if app_manager.set_app_by_index(0):
                    action = "app_change"
                    print("Button A: Jump to first app")

            elif button == "B":
                # Quick jump to second app
                if app_manager.set_app_by_index(1):
                    action = "app_change"
                    print("Button B: Jump to second app")

            elif button == "C":
                # Force refresh
                action = "refresh"
                print("Button C: Force refresh")

            elif button == "UP":
                # Previous page or previous app
                if current_app and current_app.prev_page():
                    action = "page_change"
                    print(
                        f"Button UP: Previous page ({current_app.get_current_page() + 1}/{current_app.get_total_pages()})"
                    )
                elif app_manager.prev_app():
                    action = "app_change"
                    print(
                        f"Button UP: Previous app ({app_manager.get_current_app().get_name()})"
                    )

            elif button == "DOWN":
                # Next page or next app
                if current_app and current_app.next_page():
                    action = "page_change"
                    print(
                        f"Button DOWN: Next page ({current_app.get_current_page() + 1}/{current_app.get_total_pages()})"
                    )
                elif app_manager.next_app():
                    action = "app_change"
                    print(
                        f"Button DOWN: Next app ({app_manager.get_current_app().get_name()})"
                    )

        if action:
            self.wait_for_button_release()

        return action
