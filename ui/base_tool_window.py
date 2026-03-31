# ui/base_tool_window.py
"""
Base class for all tool windows in FORENSIC X.
Includes the new AI Sidebar for contextual assistance.
"""
import os
from PyQt6.QtWidgets import (
    QDockWidget, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QFrame, QPushButton, QMessageBox, QSplitter
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from core.reporting import generate_html_report
from core.utils import get_project_root
from ui.ai_sidebar import AISidebar # Import the new sidebar

class BaseToolWindow(QDockWidget):
    """
    A dockable widget that serves as the base for all tool displays.
    It now includes an integrated AI Sidebar.
    """
    def __init__(self, tool_name, memory_manager, parent=None): # Added memory_manager
        super().__init__(tool_name, parent)
        self.tool_name = tool_name
        self.memory_manager = memory_manager # Store memory_manager
        self.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea |
            Qt.DockWidgetArea.RightDockWidgetArea |
            Qt.DockWidgetArea.BottomDockWidgetArea
        )
        self.setFloating(False)
        self.setObjectName("BaseToolWindow")

        self.main_internal_widget = QWidget()
        self.setWidget(self.main_internal_widget)
        
        # We don't need to set the stylesheet here anymore if it's in theme.qss
        # but we'll keep it for now for modularity until the final theme overhaul.
        self.main_internal_widget.setObjectName("BaseToolWindowContainer")

        # --- Main Layout changed to Horizontal Splitter ---
        self.main_layout = QHBoxLayout(self.main_internal_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_layout.addWidget(splitter)

        # --- Primary Content Area (Left side of splitter) ---
        primary_content_widget = QWidget()
        content_layout = QVBoxLayout(primary_content_widget)
        content_layout.setContentsMargins(10, 10, 10, 10)
        
        # Title bar elements (report button)
        title_button_frame = QFrame(self)
        title_button_frame.setObjectName("TitleBar")
        title_button_frame.setFixedHeight(40)
        title_button_layout = QHBoxLayout(title_button_frame)
        title_button_layout.addStretch()
        self.report_button = QPushButton("Generate Report")
        self.report_button.clicked.connect(self.generate_report)
        title_button_layout.addWidget(self.report_button)
        content_layout.addWidget(title_button_frame)

        self.output_view = QTextEdit()
        self.output_view.setReadOnly(True)
        content_layout.addWidget(self.output_view)
        
        splitter.addWidget(primary_content_widget)

        # --- AI Sidebar (Right side of splitter) ---
        self.ai_sidebar = AISidebar(
            parent_tool_name=self.tool_name, 
            memory_manager=self.memory_manager, # Pass memory_manager
            parent=self.main_internal_widget
        )
        splitter.addWidget(self.ai_sidebar)

        splitter.setSizes([700, 300]) # Initial size ratio

    def set_output(self, text):
        """Sets the text content of the main output view."""
        self.output_view.setText(text)

    def generate_report(self):
        """Generates an HTML report from the tool's output."""
        root_dir = get_project_root()
        cases_dir = os.path.join(root_dir, "cases")
        if not os.path.exists(cases_dir):
            os.makedirs(cases_dir)
            
        report_path = os.path.join(cases_dir, f"{self.tool_name.replace(' ', '_')}_report.html")
        data = self.output_view.toPlainText()
        
        if generate_html_report(self.tool_name, data, report_path):
            QMessageBox.information(self, "Report Generated", f"Report saved to:\n{report_path}")
        else:
            QMessageBox.warning(self, "Report Generation Failed", "Could not generate the report.")