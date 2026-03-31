# ui/remnux_window.py
import os
import logging
import json
import datetime
from typing import Optional, Dict, Any

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QTextEdit, QFileDialog, QLabel, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from .base_tool_window import BaseToolWindow
from tools.malware.remnux.remnux_manager import RemnuxManager

# Setup logging
logger = logging.getLogger(__name__)

class RemnuxWindow(BaseToolWindow):
    """
    A PyQt6 window for interacting with the simulated REMnux toolkit.
    Allows users to perform YARA scans and static analysis on files.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__("REMnux Toolkit Analysis", parent)
        self.remnux_manager = RemnuxManager()
        self.logger = logging.getLogger(self.__class__.__name__)
        self.logger.info("RemnuxWindow initialized.")

        self._init_ui()

    def _init_ui(self) -> None:
        """Initializes the UI elements of the window."""
        # Path Input and Browse
        path_layout = QHBoxLayout()
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("Enter path to file for REMnux analysis...")
        path_layout.addWidget(self.path_input)

        browse_button = QPushButton("Browse...")
        browse_button.clicked.connect(self._browse_path)
        path_layout.addWidget(browse_button)
        self.main_layout.insertLayout(1, path_layout) # Insert after title bar

        # Action Buttons
        button_layout = QHBoxLayout()
        self.yara_scan_button = QPushButton("Run YARA Scan")
        self.yara_scan_button.clicked.connect(self._run_yara_scan)
        button_layout.addWidget(self.yara_scan_button)

        self.static_analyze_button = QPushButton("Static Analyze")
        self.static_analyze_button.clicked.connect(self._run_static_analysis)
        button_layout.addWidget(self.static_analyze_button)
        self.main_layout.insertLayout(2, button_layout)

        # Progress/Logging Area
        self.progress_log = QTextEdit()
        self.progress_log.setReadOnly(True)
        self.progress_log.setStyleSheet("background-color: #070e14; color: #b8d7ff; border: 1px solid #134074;") # Theme style
        self.main_layout.insertWidget(3, self.progress_log)
        
        # Output Display (inherits self.output_view from BaseToolWindow)
        # self.output_view is already part of BaseToolWindow

    def _browse_path(self) -> None:
        """Opens a file dialog to select a file for analysis."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Select File for REMnux Analysis", "")
        if file_path:
            self.path_input.setText(file_path)
            self.logger.debug(f"Selected file: {file_path}")

    def _log_progress(self, message: str) -> None:
        """Logs messages to the progress log area and console."""
        self.progress_log.append(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {message}")
        self.logger.info(message)

    def _set_ui_enabled(self, enabled: bool) -> None:
        """Enables/disables UI elements during processing."""
        self.path_input.setEnabled(enabled)
        self.yara_scan_button.setEnabled(enabled)
        self.static_analyze_button.setEnabled(enabled)

    def _display_report(self, report_data: Dict[str, Any], title: str = "REMnux Report") -> None:
        """Displays the REMnux report in the output view."""
        if report_data.get("error"):
            self.set_output(f"<h3><font color='red'>Error in {title}:</font></h3><pre>{report_data['error']}</pre>")
            self._log_progress(f"Error in {title}: {report_data['error']}")
        else:
            self.set_output(f"<h3><font color='#4ea8de'>{title} Summary:</font></h3>"
                            f"<p>{report_data.get('summary', 'No summary provided.')}</p>"
                            f"<h3><font color='#4ea8de'>Full Evidence Model (JSON):</font></h3>"
                            f"<pre>{json.dumps(report_data, indent=2)}</pre>")
            self._log_progress(f"{title} completed. Summary: {report_data.get('summary')}")

    def _run_yara_scan(self) -> None:
        """Executes a YARA scan."""
        path = self.path_input.text()
        if not path:
            QMessageBox.warning(self, "Input Error", "Please provide a file path for YARA scan.")
            return

        self._log_progress(f"Starting YARA scan for: {path}")
        self._set_ui_enabled(False)
        worker = RemnuxWorker(self.remnux_manager.yara_scan, {"path": path})
        worker.result_ready.connect(lambda res: self._display_report(res, "YARA Scan Report"))
        worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        worker.finished.connect(lambda: self._set_ui_enabled(True))
        worker.start()

    def _run_static_analysis(self) -> None:
        """Executes static analysis."""
        path = self.path_input.text()
        if not path:
            QMessageBox.warning(self, "Input Error", "Please provide a file path for static analysis.")
            return

        self._log_progress(f"Starting static analysis for: {path}")
        self._set_ui_enabled(False)
        worker = RemnuxWorker(self.remnux_manager.static_analyze, {"path": path})
        worker.result_ready.connect(lambda res: self._display_report(res, "Static Analysis Report"))
        worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        worker.finished.connect(lambda: self._set_ui_enabled(True))
        worker.start()


# Worker thread for REMnux operations
class RemnuxWorker(QThread):
    result_ready = pyqtSignal(dict)
    error_ready = pyqtSignal(str)

    def __init__(self, func: Any, kwargs: Dict[str, Any]) -> None:
        super().__init__()
        self.func = func
        self.kwargs = kwargs

    def run(self) -> None:
        """Executes the given REMnux operation function in a separate thread."""
        try:
            result = self.func(**self.kwargs)
            self.result_ready.emit(result)
        except Exception as e:
            self.error_ready.emit(str(e))


if __name__ == "__main__":
    import sys
    from PyQt6.QtWidgets import QApplication
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    app = QApplication(sys.argv)
    window = RemnuxWindow()
    window.show()
    sys.exit(app.exec())
