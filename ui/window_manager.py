# ui/window_manager.py
from PyQt6.QtCore import QPoint
from PyQt6.QtWidgets import QApplication

class WindowManager:
    """
    Manages the placement of new windows to avoid overlapping.
    """
    def __init__(self, parent_window):
        self.parent = parent_window
        self.offset = QPoint(40, 40)
        self.last_position = None
        self.reset()

    def reset(self):
        """Resets the starting position to the top-right of the parent window."""
        parent_geo = self.parent.geometry()
        screen_geo = self.parent.screen().availableGeometry()
        
        # Start at top-left of parent, then offset
        start_x = parent_geo.x() + 150
        start_y = parent_geo.y() + 100

        # Ensure starting position is not off-screen
        if start_x > screen_geo.width() - 400:
            start_x = screen_geo.width() - 800
        if start_y > screen_geo.height() - 400:
            start_y = screen_geo.height() - 600
            
        self.initial_position = QPoint(start_x, start_y)
        self.last_position = self.initial_position

    def get_new_window_position(self, window_size):
        """
        Calculates a cascaded position for a new window.
        """
        screen_geo = self.parent.screen().availableGeometry()
        
        # Calculate next position
        next_pos = self.last_position + self.offset

        # Check if the new position would push the window off-screen
        if (next_pos.x() + window_size.width() > screen_geo.width() or
            next_pos.y() + window_size.height() > screen_geo.height()):
            self.reset()
            self.last_position = self.initial_position
            return self.initial_position

        self.last_position = next_pos
        return next_pos
