# ui/hud_theme.py
"""
Manages the global theme properties for the FORENSIC X application.
This includes color palettes, animation properties, and dynamic QSS generation
to maintain a consistent BlackOps HUD aesthetic.
"""
from PyQt6.QtGui import QColor

class HUDTheme:
    """
    A class to define and manage the color palettes and styles.
    """
    def __init__(self):
        self.themes = {
            "Amber": {
                "primary": QColor("#ffb86b"),
                "secondary": QColor("#ffc98b"),
                "background_dark": QColor("#050505"),
                "background_medium": QColor("#0A0A0A"),
                "background_light": QColor("#0d1b2a"),
                "border_strong": QColor("#0f3d73"),
                "border_medium": QColor("#134074"),
                "text_light": QColor("#e0e1dd"),
                "text_highlight": QColor("#4ea8de"),
            },
            "Cyan": {
                "primary": QColor("#6be0ff"),
                "secondary": QColor("#8bfdff"),
                "background_dark": QColor("#05080A"),
                "background_medium": QColor("#0A0F12"),
                "background_light": QColor("#0d1a24"),
                "border_strong": QColor("#0f5b73"),
                "border_medium": QColor("#136f8a"),
                "text_light": QColor("#e0e1dd"),
                "text_highlight": QColor("#ff79c6"),
            },
            "Red": {
                "primary": QColor("#ff5555"),
                "secondary": QColor("#ff6e67"),
                "background_dark": QColor("#080505"),
                "background_medium": QColor("#100A0A"),
                "background_light": QColor("#2a0d0d"),
                "border_strong": QColor("#730f0f"),
                "border_medium": QColor("#8a1313"),
                "text_light": QColor("#e0e1dd"),
                "text_highlight": QColor("#50fa7b"),
            }
        }
        self.current_theme = "Amber"

    def get_current_palette(self):
        """Returns the dictionary for the currently selected theme."""
        return self.themes.get(self.current_theme, self.themes["Amber"])

    def set_theme(self, theme_name: str):
        """
        Sets the active theme.
        
        Args:
            theme_name (str): The name of the theme to activate ("Amber", "Cyan", "Red").
        """
        if theme_name in self.themes:
            self.current_theme = theme_name
            print(f"Theme changed to: {theme_name}")
            # TODO: Add a signal mechanism here to notify the app to reload its stylesheet.

    def generate_qss(self, theme_name="Amber"):
        """
        Generates a dynamic QSS string based on the selected theme.
        This allows for easy switching of the entire UI's color scheme.
        
        Args:
            theme_name (str): The name of the theme to generate QSS for.
            
        Returns:
            str: A complete QSS stylesheet string.
        """
        palette = self.themes.get(theme_name, self.themes["Amber"])

        qss = f"""
            /* --- Base Styles --- */
            * {{
                color: {palette['primary'].name()};
                font-family: "Orbitron", sans-serif;
            }}

            QMainWindow, QWidget {{
                background-color: {palette['background_dark'].name()};
            }}
            
            /* --- Docking & Main Window --- */
            QMainWindow::separator {{
                background: {palette['primary'].name()};
                width: 1px;
                height: 1px;
            }}
            QDockWidget {{
                titlebar-close-icon: url(none); /* Optional: Hide default buttons */
                titlebar-normal-icon: url(none);
            }}
            QDockWidget::title {{
                background: {palette['background_light'].name()};
                border: 1px solid {palette['border_strong'].name()};
                padding: 5px;
                font-weight: bold;
                color: {palette['text_highlight'].name()};
            }}

            /* --- Frames & Panels --- */
            QFrame, QWidget#main_internal_widget {{
                background-color: transparent;
            }}
            
            #BaseToolWindowContainer, #aiSidebar, #detailsPanel, 
            #caseOverviewPanel, .QFrame {{
                background-color: qlineargradient(
                    spread:pad, x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(10, 20, 30, 150), 
                    stop:1 {palette['background_medium'].name()}
                );
                border: 1px solid {palette['border_strong'].name()};
                border-radius: 4px;
            }}

            /* --- Text & Input --- */
            QLabel {{
                background-color: transparent;
                color: {palette['text_light'].name()};
            }}
            QLabel#toolTitle, QLabel#caseTitle {{
                color: {palette['text_highlight'].name()};
                font-size: 20px;
            }}
            
            QTextEdit, QLineEdit {{
                background-color: {palette['background_dark'].name()};
                color: {palette['text_light'].name()};
                border: 1px solid {palette['border_medium'].name()};
                padding: 5px;
                font-family: "ShareTechMono", monospace;
            }}

            /* --- Buttons --- */
            QPushButton {{
                background-color: {palette['background_light'].name()};
                border: 1px solid {palette['primary'].name()};
                padding: 8px;
                color: {palette['primary'].name()};
                font-weight: bold;
                border-radius: 3px;
            }}
            QPushButton:hover {{
                background-color: {palette['primary'].name()};
                color: {palette['background_dark'].name()};
                border: 1px solid {palette['secondary'].name()};
            }}
            QPushButton:pressed {{
                background-color: {palette['secondary'].name()};
            }}
        """
        return qss

# Global theme instance
hud_theme_manager = HUDTheme()
