# main.py -- FORENSIC X (Tier 4) Ultra Command Center
import sys
import os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from ui.main_window import MainWindow
from ui.hud_theme import hud_theme_manager # Import the theme manager
from tools.sift.sift_manager import SIFTManager

sift = SIFTManager()

def run_app():
    app = QApplication(sys.argv)

    # Load stylesheet using the HUD theme manager
    try:
        app.setStyleSheet(hud_theme_manager.generate_qss(hud_theme_manager.current_theme))
    except Exception as e:
        print(f"Error loading stylesheet: {e}. Using default style.")

    try:
        # Show main window directly
        main_window = MainWindow()
        main_window.show()
    except Exception as e:
        print(f"Error initializing or showing MainWindow: {e}")
        sys.exit(1)
    
    sys.exit(app.exec())

if __name__ == "__main__":
    run_app()
