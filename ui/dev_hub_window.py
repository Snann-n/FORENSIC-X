
import sys
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QTextBrowser, QDialog,
    QHBoxLayout, QListWidget, QStackedWidget, QListWidgetItem,
    QLabel
)
from PyQt6.QtGui import QIcon, QFont, QColor, QPalette
from PyQt6.QtCore import Qt, QSize

class DevHubWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Development Hub")
        self.setModal(False)
        self.setGeometry(200, 200, 1000, 700)
        self.setObjectName("DevHubWindow")

        # Set the main layout
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Navigation Panel
        nav_panel = QWidget()
        nav_panel.setObjectName("NavPanel")
        nav_layout = QVBoxLayout(nav_panel)
        nav_layout.setContentsMargins(10, 10, 10, 10)
        nav_layout.setSpacing(10)
        nav_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Content Panel
        self.content_stack = QStackedWidget()

        # Set up the list widget for navigation
        self.nav_list = QListWidget()
        self.nav_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.nav_list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav_list.setFrameShape(QListWidget.Shape.NoFrame)
        self.nav_list.itemClicked.connect(self.switch_page)

        # Add items to navigation and content stack
        self.add_nav_item("Getting Started", "docs/getting_started.md")
        self.add_nav_item("API Documentation", "docs/api_reference.md")
        self.add_nav_item("SDKs & Tools", "docs/sdks_and_tools.md")
        self.add_nav_item("Style Guide", "docs/style_guide.md")
        
        nav_layout.addWidget(self.nav_list)
        
        main_layout.addWidget(nav_panel, 1)
        main_layout.addWidget(self.content_stack, 4)

        self.load_docs()


    def add_nav_item(self, title, doc_path):
        # Create content widget
        content_widget = QTextBrowser()
        content_widget.setOpenExternalLinks(True)
        content_widget.setObjectName("ContentWidget")
        content_widget.setProperty("doc_path", doc_path) # Store path for later loading
        self.content_stack.addWidget(content_widget)

        # Create nav item
        item = QListWidgetItem(title)
        item.setSizeHint(QSize(0, 40))
        self.nav_list.addItem(item)


    def switch_page(self, item):
        self.nav_list.setCurrentItem(item)
        index = self.nav_list.row(item)
        self.content_stack.setCurrentIndex(index)

    def load_docs(self):
        for i in range(self.content_stack.count()):
            widget = self.content_stack.widget(i)
            doc_path = widget.property("doc_path")
            try:
                with open(doc_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                widget.setMarkdown(content)
            except FileNotFoundError:
                widget.setMarkdown(f"# `{doc_path}` not found.\n\nPlease create this documentation file.")
            except Exception as e:
                widget.setMarkdown(f"# Error Loading Document\n\nCould not load `{doc_path}`.\n\n**Error:**\n```\n{e}\n```")

        # Set initial page
        if self.nav_list.count() > 0:
            self.nav_list.setCurrentRow(0)
            self.content_stack.setCurrentIndex(0)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    # Apply a dark theme (similar to the main app)
    app.setStyle('Fusion')
    dark_palette = QPalette()
    dark_palette.setColor(QPalette.ColorRole.Window, QColor(25, 28, 32))
    dark_palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
    dark_palette.setColor(QPalette.ColorRole.Base, QColor(35, 38, 42))
    dark_palette.setColor(QPalette.ColorRole.AlternateBase, QColor(45, 48, 52))
    dark_palette.setColor(QPalette.ColorRole.ToolTipBase, Qt.GlobalColor.white)
    dark_palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.white)
    dark_palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
    dark_palette.setColor(QPalette.ColorRole.Button, QColor(45, 48, 52))
    dark_palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
    dark_palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
    dark_palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
    dark_palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
    dark_palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.black)
    app.setPalette(dark_palette)

    # Custom styling for the Dev Hub
    app.setStyleSheet("""
        #DevHubWindow {
            background-color: #191C20;
        }
        #NavPanel {
            background-color: #23262A;
            border-right: 1px solid #111;
        }
        QListWidget {
            background-color: transparent;
            color: #E0E0E0;
            font-size: 14px;
        }
        QListWidget::item {
            padding: 10px;
            border-bottom: 1px solid #333;
        }
        QListWidget::item:hover {
            background-color: #2A2D31;
        }
        QListWidget::item:selected {
            background-color: #007ACC; /* A nice blue for selection */
            color: white;
            font-weight: bold;
        }
        #ContentWidget {
            background-color: #191C20;
            border: none;
            color: #E0E0E0;
            padding: 20px;
        }
        QTextBrowser h1 {
            font-size: 24px;
            font-weight: bold;
            color: #00AEEF;
            border-bottom: 2px solid #00AEEF;
            padding-bottom: 10px;
            margin-bottom: 15px;
        }
        QTextBrowser h2 {
            font-size: 20px;
            font-weight: bold;
            color: #E0E0E0;
            border-bottom: 1px solid #444;
            padding-bottom: 5px;
            margin-top: 20px;
            margin-bottom: 10px;
        }
        QTextBrowser code {
            background-color: #282c34;
            color: #abb2bf;
            font-family: 'Share Tech Mono', monospace;
            padding: 2px 5px;
            border-radius: 4px;
        }
        QTextBrowser pre {
            background-color: #282c34;
            border: 1px solid #222;
            padding: 10px;
            border-radius: 5px;
            font-family: 'Share Tech Mono', monospace;
        }
    """)

    dialog = DevHubWindow()
    dialog.show()
    sys.exit(app.exec())
