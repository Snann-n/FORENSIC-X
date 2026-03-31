# ui/log_correlation_window.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QTextEdit, QFileDialog, QMessageBox, QLabel, QListWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
import logging
import os
import datetime
import json
from typing import Any, Dict, List, Optional
from .base_tool_window import BaseToolWindow
from core.log_correlator import LogCorrelator

class LogCorrelationWindow(BaseToolWindow):
    """
    A PyQt6 window for AI-Powered Log Correlation and Anomaly Detection.
    Allows users to import log files, correlate events, and detect anomalies.
    """

    def __init__(self, parent: QWidget = None) -> None:
        super().__init__("Log Correlation & Anomaly Detection", parent)
        self.log_correlator = LogCorrelator()
        self.log_data_store: List[Dict[str, Any]] = [] # To store parsed log entries
        self.logger = logging.getLogger(self.__class__.__name__)
        self.logger.info("LogCorrelationWindow initialized.")

        self._init_ui()

    def _init_ui(self) -> None:
        """Initializes the UI elements of the window."""
        # Log File Input and Browse
        log_file_layout = QHBoxLayout()
        self.log_file_input = QLineEdit()
        self.log_file_input.setPlaceholderText("Select log file to import...")
        log_file_layout.addWidget(self.log_file_input)

        browse_log_button = QPushButton("Browse Log...")
        browse_log_button.clicked.connect(self._browse_log_file)
        log_file_layout.addWidget(browse_log_button)

        import_log_button = QPushButton("Import Log")
        import_log_button.clicked.connect(self._import_log_file)
        log_file_layout.addWidget(import_log_button)
        self.main_layout.insertLayout(1, log_file_layout)

        # Imported Logs List
        self.imported_logs_list = QListWidget()
        self.imported_logs_list.setFixedHeight(100)
        self.main_layout.insertWidget(2, self.imported_logs_list)

        # Control Buttons
        control_buttons_layout = QHBoxLayout()
        self.correlate_button = QPushButton("Correlate Logs")
        self.correlate_button.clicked.connect(self._correlate_logs)
        control_buttons_layout.addWidget(self.correlate_button)

        self.anomaly_button = QPushButton("Detect Anomalies")
        self.anomaly_button.clicked.connect(self._detect_anomaly)
        control_buttons_layout.addWidget(self.anomaly_button)
        self.main_layout.insertLayout(3, control_buttons_layout)

        # Output Text Edit (inherits from BaseToolWindow.output_view)
        # self.output_view is already part of BaseToolWindow

    def _browse_log_file(self) -> None:
        """Opens a file dialog to select a log file."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Log File", "", "Log Files (*.log *.txt);;All Files (*)")
        if file_path:
            self.log_file_input.setText(file_path)
            self.logger.debug(f"Selected log file: {file_path}")

    def _import_log_file(self) -> None:
        """Imports the selected log file and adds it to the list."""
        log_path = self.log_file_input.text()
        if not log_path or not os.path.exists(log_path):
            QMessageBox.warning(self, "Input Error", "Please select a valid log file.")
            return

        # In a real scenario, this would parse the log file content.
        # For now, we just add the path to our internal list and UI.
        self.imported_logs_list.addItem(os.path.basename(log_path))
        self.log_data_store.extend(parsed_entries) # Add parsed entries to store
        self.set_output(f"Imported {len(parsed_entries)} entries from {os.path.basename(log_path)}\n")
        self.logger.info(f"Log file imported: {log_path}")

    def _correlate_logs(self) -> None:
        """Initiates the log correlation process."""
        if not self.log_data_store:
            QMessageBox.warning(self, "No Logs", "Please import log files first.")
            return

        self.set_output("Initiating log correlation...\n")
        self._log_progress("Starting log correlation.")
        self._set_ui_enabled(False)
        
        worker = LogCorrelatorWorker(self.log_correlator.correlate, {"log_entries": self.log_data_store})
        worker.result_ready.connect(lambda res: self._display_correlation_results(res))
        worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        worker.finished.connect(lambda: self._set_ui_enabled(True))
        worker.start()

    def _detect_anomaly(self) -> None:
        """Initiates the anomaly detection process."""
        if not self.log_data_store:
            QMessageBox.warning(self, "No Logs", "Please import log files first.")
            return

        self.set_output("Initiating anomaly detection...\n")
        self._log_progress("Starting anomaly detection.")
        self._set_ui_enabled(False)

        worker = LogCorrelatorWorker(self.log_correlator.detect_anomalies, {"correlated_events": self.log_correlator.correlate(self.log_data_store)}) # Pass correlated events
        worker.result_ready.connect(lambda res: self._display_anomaly_results(res))
        worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        worker.finished.connect(lambda: self._set_ui_enabled(True))
        worker.start()

    def _display_correlation_results(self, results: Any) -> None:
        """Displays formatted correlation results."""
        self.set_output(f"<h3><font color='#4ea8de'>Log Correlation Results:</font></h3><pre>{json.dumps(results, indent=2)}</pre>")
        self._log_progress("Displayed correlation results.")

    def _display_anomaly_results(self, results: Any) -> None:
        """Displays formatted anomaly detection results."""
        self.set_output(f"<h3><font color='red'>Anomaly Detection Results:</font></h3><pre>{json.dumps(results, indent=2)}</pre>")
        self._log_progress("Displayed anomaly detection results.")

    def _log_progress(self, message: str) -> None:
        """Internal helper to log messages to console and potentially a status bar."""
        self.logger.info(message)


class LogCorrelatorWorker(QThread):
    result_ready = pyqtSignal(object)
    error_ready = pyqtSignal(str)

    def __init__(self, func: Any, kwargs: Dict[str, Any]) -> None:
        super().__init__()
        self.func = func
        self.kwargs = kwargs

    def run(self) -> None:
        """Executes the given LogCorrelator function in a separate thread."""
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
    window = LogCorrelationWindow()
    window.show()
    sys.exit(app.exec())
