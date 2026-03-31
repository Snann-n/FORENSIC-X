# ui/mobile_forensics_window.py
import os
import logging
import json
import datetime
from typing import Optional, Any, Dict, List # Added Dict, List
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QTextEdit, QFileDialog, QLabel, QMessageBox, QComboBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from .base_tool_window import BaseToolWindow
from tools.mobile_forensics.mobile_forensics_app import MobileForensicsController

# Setup logging
logger = logging.getLogger(__name__)

# Docstring for AI Planner:
# AI Planner tasks for Mobile Forensics modules:
# MOBILE_UFED_PARSE: Parses data from a UFED mobile forensics export.
# MOBILE_AXIOM_ANALYZE: Analyzes data from a Magnet AXIOM mobile forensics export.
# MOBILE_OXYGEN_EXTRACT: Extracts and analyzes data from Oxygen Forensic Detective exports.
# MOBILE_CHIPOFF_RECOVER: Decodes and reconstructs data from raw NAND chip-off dumps.

class MobileForensicsWindow(BaseToolWindow):
    """
    A PyQt6 window for interacting with the Mobile Forensics suite.
    Allows users to load and analyze various mobile forensic export types.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__("Mobile Forensics App", parent)
        self.controller = MobileForensicsController()
        self.logger = logging.getLogger(self.__class__.__name__)
        self.logger.info("MobileForensicsWindow initialized.")

        self._init_ui()

    def _init_ui(self) -> None:
        """Initializes the UI elements of the window."""
        # Main layout is already self.main_layout (QVBoxLayout) from BaseToolWindow

        # Path Input and Browse
        path_layout = QHBoxLayout()
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("Enter path to mobile forensics export (.xml, .zip, .json, folder, .bin)...")
        path_layout.addWidget(self.path_input)

        browse_button = QPushButton("Browse...")
        browse_button.clicked.connect(self._browse_path)
        path_layout.addWidget(browse_button)
        self.main_layout.insertLayout(1, path_layout) # Insert after title bar

        # Action Buttons
        button_layout = QHBoxLayout()
        self.ufed_button = QPushButton("Load UFED")
        self.ufed_button.clicked.connect(self._run_ufed)
        button_layout.addWidget(self.ufed_button)

        self.axiom_button = QPushButton("Analyze AXIOM")
        self.axiom_button.clicked.connect(self._run_axiom)
        button_layout.addWidget(self.axiom_button)

        self.oxygen_button = QPushButton("Run Oxygen")
        self.oxygen_button.clicked.connect(self._run_oxygen)
        button_layout.addWidget(self.oxygen_button)

        self.chipoff_button = QPushButton("Decode Chip-Off")
        self.chipoff_button.clicked.connect(self._run_chipoff)
        button_layout.addWidget(self.chipoff_button)
        
        # Combined Report Button
        self.combine_reports_button = QPushButton("Compose Combined Report")
        self.combine_reports_button.clicked.connect(self._compose_combined_report)
        button_layout.addWidget(self.combine_reports_button)

        self.main_layout.insertLayout(2, button_layout)

        # Progress/Logging Area
        self.progress_log = QTextEdit()
        self.progress_log.setReadOnly(True)
        self.progress_log.setStyleSheet("background-color: #070e14; color: #b8d7ff; border: 1px solid #134074;") # Theme style
        self.main_layout.insertWidget(3, self.progress_log)
        
        # Output Display (inherits self.output_view from BaseToolWindow)
        # self.output_view is already part of BaseToolWindow

        self.evidence_reports: List[Dict[str, Any]] = [] # Store individual reports for combining

    def _browse_path(self) -> None:
        """Opens a file dialog to select an export file or directory."""
        # For mobile forensics, it could be a file or a folder
        path = QFileDialog.getExistingDirectory(self, "Select Mobile Export Folder")
        if not path:
            path, _ = QFileDialog.getOpenFileName(self, "Select Mobile Export File")
        
        if path:
            self.path_input.setText(path)
            self.logger.debug(f"Selected path: {path}")

    def _log_progress(self, message: str) -> None:
        """Logs messages to the progress log area."""
        self.progress_log.append(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {message}")
        self.logger.info(message)

    def _display_result(self, result: Dict[str, Any], tool_name: str) -> None:
        """Displays the result in the main output view and stores the report."""
        if result.get("error"):
            self.set_output(f"<h3><font color='red'>Error in {tool_name}:</font></h3><pre>{result['error']}</pre>")
            self._log_progress(f"Error in {tool_name}: {result['error']}")
        else:
            self.set_output(f"<h3><font color='#4ea8de'>{tool_name} Report Summary:</font></h3>"
                            f"<p>{result.get('summary', 'No summary provided.')}</p>"
                            f"<h3><font color='#4ea8de'>Full Report (JSON):</font></h3>"
                            f"<pre>{json.dumps(result, indent=2)}</pre>")
            self._log_progress(f"{tool_name} completed. Summary: {result.get('summary')}")
            self.evidence_reports.append(result) # Store the successful report
            self._log_progress(f"Report from {tool_name} added to combined list ({len(self.evidence_reports)} reports).")

    def _run_ufed(self) -> None:
        """Executes UFED parsing."""
        path = self.path_input.text()
        if not path:
            QMessageBox.warning(self, "Input Error", "Please provide a path for the UFED export.")
            return
        
        self._log_progress(f"Starting UFED analysis for: {path}")
        self._set_ui_enabled(False) # Disable UI during processing
        worker = MobileForensicsWorker(self.controller.run_ufed, {"path": path})
        worker.result_ready.connect(lambda res: self._display_result(res, "UFED Loader"))
        worker.finished.connect(lambda: self._set_ui_enabled(True))
        worker.start()

    def _run_axiom(self) -> None:
        """Executes AXIOM parsing."""
        path = self.path_input.text()
        if not path:
            QMessageBox.warning(self, "Input Error", "Please provide a path for the AXIOM export.")
            return

        self._log_progress(f"Starting AXIOM analysis for: {path}")
        self._set_ui_enabled(False)
        worker = MobileForensicsWorker(self.controller.run_axiom, {"path": path})
        worker.result_ready.connect(lambda res: self._display_result(res, "AXIOM Parser"))
        worker.finished.connect(lambda: self._set_ui_enabled(True))
        worker.start()

    def _run_oxygen(self) -> None:
        """Executes Oxygen analysis."""
        path = self.path_input.text()
        if not path:
            QMessageBox.warning(self, "Input Error", "Please provide a path for the Oxygen data.")
            return

        self._log_progress(f"Starting Oxygen analysis for: {path}")
        self._set_ui_enabled(False)
        worker = MobileForensicsWorker(self.controller.run_oxygen, {"path": path})
        worker.result_ready.connect(lambda res: self._display_result(res, "Oxygen Bridge"))
        worker.finished.connect(lambda: self._set_ui_enabled(True))
        worker.start()

    def _run_chipoff(self) -> None:
        """Executes Chip-Off decoding."""
        path = self.path_input.text()
        if not path:
            QMessageBox.warning(self, "Input Error", "Please provide a path for the Chip-Off dump.")
            return

        self._log_progress(f"Starting Chip-Off decoding for: {path}")
        self._set_ui_enabled(False)
        worker = MobileForensicsWorker(self.controller.run_chipoff, {"path": path})
        worker.result_ready.connect(lambda res: self._display_result(res, "Chip-Off Decoder"))
        worker.finished.connect(lambda: self._set_ui_enabled(True))
        worker.start()
    
    def _compose_combined_report(self) -> None:
        """Composes a combined report from all collected evidence."""
        if not self.evidence_reports:
            QMessageBox.information(self, "No Reports", "No individual reports have been generated yet to combine.")
            return
        
        self._log_progress(f"Composing combined report from {len(self.evidence_reports)} individual reports.")
        self._set_ui_enabled(False)
        worker = MobileForensicsWorker(self.controller.compose_combined_report, {"evidence_list": self.evidence_reports})
        worker.result_ready.connect(lambda res: self._display_result(res, "Combined Mobile Report"))
        worker.finished.connect(lambda: self._set_ui_enabled(True))
        worker.start()

    def _set_ui_enabled(self, enabled: bool) -> None:
        """Enables/disables UI elements during processing."""
        self.path_input.setEnabled(enabled)
        self.ufed_button.setEnabled(enabled)
        self.axiom_button.setEnabled(enabled)
        self.oxygen_button.setEnabled(enabled)
        self.chipoff_button.setEnabled(enabled)
        self.combine_reports_button.setEnabled(enabled)

# Worker thread for Mobile Forensics operations
class MobileForensicsWorker(QThread):
    result_ready = pyqtSignal(dict)
    error_ready = pyqtSignal(str) # Not currently used, but good for robust error handling

    def __init__(self, func: Any, kwargs: Dict[str, Any]) -> None:
        super().__init__()
        self.func = func
        self.kwargs = kwargs

    def run(self) -> None:
        """Executes the given controller function in a separate thread."""
        try:
            result = self.func(**self.kwargs)
            self.result_ready.emit(result)
        except Exception as e:
            self.error_ready.emit(str(e))
            self.result_ready.emit({"error": str(e), "summary": f"Operation failed: {e}"})

# Example usage within a main guard
if __name__ == "__main__":
    import sys
    from PyQt6.QtWidgets import QApplication
    # For standalone testing, you'd need a dummy BaseToolWindow parent or adjust
    # This example shows how to run the window.
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    app = QApplication(sys.argv)
    window = MobileForensicsWindow()
    window.show()
    sys.exit(app.exec())
