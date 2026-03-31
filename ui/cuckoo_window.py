# ui/cuckoo_window.py
import os
import logging
import json
import datetime
from typing import Optional, Dict, Any

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QTextEdit, QFileDialog, QLabel, QMessageBox, QComboBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from .base_tool_window import BaseToolWindow
from tools.malware.cuckoo.cuckoo_manager import CuckooManager
from tools.malware.cuckoo.cuckoo_submitter import CuckooSubmitter
from tools.malware.cuckoo.cuckoo_results_parser import CuckooResultsParser

# Setup logging
logger = logging.getLogger(__name__)

class CuckooWindow(BaseToolWindow):
    """
    A PyQt6 window for interacting with the simulated Cuckoo Sandbox.
    Allows users to submit files for analysis, fetch reports, and run full analysis pipelines.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__("Cuckoo Sandbox Analysis", parent)
        self.cuckoo_manager = CuckooManager()
        self.cuckoo_submitter = CuckooSubmitter(self.cuckoo_manager)
        self.cuckoo_parser = CuckooResultsParser()
        self.logger = logging.getLogger(self.__class__.__name__)
        self.logger.info("CuckooWindow initialized.")

        self._init_ui()
        self.current_task_id: Optional[str] = None # To keep track of submitted tasks

    def _init_ui(self) -> None:
        """Initializes the UI elements of the window."""
        # Path Input and Browse
        path_layout = QHBoxLayout()
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("Enter path to file for Cuckoo analysis...")
        path_layout.addWidget(self.path_input)

        browse_button = QPushButton("Browse...")
        browse_button.clicked.connect(self._browse_path)
        path_layout.addWidget(browse_button)
        self.main_layout.insertLayout(1, path_layout) # Insert after title bar

        # Task ID Input (for fetching reports of existing tasks)
        task_id_layout = QHBoxLayout()
        self.task_id_input = QLineEdit()
        self.task_id_input.setPlaceholderText("Enter Cuckoo Task ID (optional, for fetching reports)...")
        task_id_layout.addWidget(self.task_id_input)
        self.main_layout.insertLayout(2, task_id_layout)

        # Action Buttons
        button_layout = QHBoxLayout()
        self.submit_button = QPushButton("Submit to Cuckoo")
        self.submit_button.clicked.connect(self._submit_file_to_cuckoo)
        button_layout.addWidget(self.submit_button)

        self.fetch_report_button = QPushButton("Fetch Report")
        self.fetch_report_button.clicked.connect(self._fetch_cuckoo_report)
        button_layout.addWidget(self.fetch_report_button)

        self.run_full_analysis_button = QPushButton("Run Full Analysis")
        self.run_full_analysis_button.clicked.connect(self._run_full_cuckoo_analysis)
        button_layout.addWidget(self.run_full_analysis_button)
        self.main_layout.insertLayout(3, button_layout)

        # Progress/Logging Area
        self.progress_log = QTextEdit()
        self.progress_log.setReadOnly(True)
        self.progress_log.setStyleSheet("background-color: #070e14; color: #b8d7ff; border: 1px solid #134074;") # Theme style
        self.main_layout.insertWidget(4, self.progress_log)
        
        # Output Display (inherits self.output_view from BaseToolWindow)
        # self.output_view is already part of BaseToolWindow

    def _browse_path(self) -> None:
        """Opens a file dialog to select a file for analysis."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Select File for Cuckoo Analysis", "")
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
        self.task_id_input.setEnabled(enabled)
        self.submit_button.setEnabled(enabled)
        self.fetch_report_button.setEnabled(enabled)
        self.run_full_analysis_button.setEnabled(enabled)

    def _display_report(self, report_data: Dict[str, Any], title: str = "Cuckoo Report") -> None:
        """Displays the Cuckoo report in the output view."""
        if report_data.get("error"):
            self.set_output(f"<h3><font color='red'>Error in {title}:</font></h3><pre>{report_data['error']}</pre>")
            self._log_progress(f"Error in {title}: {report_data['error']}")
        else:
            # Display raw JSON or parsed evidence model
            if report_data.get("summary"): # It's likely a parsed evidence model
                parsed_evidence = report_data
                self.set_output(f"<h3><font color='#4ea8de'>{title} Summary:</font></h3>"
                                f"<p>{parsed_evidence.get('summary', 'No summary provided.')}</p>"
                                f"<h3><font color='#4ea8de'>Full Evidence Model (JSON):</font></h3>"
                                f"<pre>{json.dumps(parsed_evidence, indent=2)}</pre>")
                self._log_progress(f"{title} completed. Summary: {parsed_evidence.get('summary')}")
            else: # Likely a raw Cuckoo report
                self.set_output(f"<h3><font color='#4ea8de'>{title} (Raw JSON):</font></h3>"
                                f"<pre>{json.dumps(report_data, indent=2)}</pre>")
                self._log_progress(f"{title} (Raw JSON) displayed.")


    def _submit_file_to_cuckoo(self) -> None:
        """Submits the selected file to Cuckoo Sandbox."""
        path = self.path_input.text()
        if not path:
            QMessageBox.warning(self, "Input Error", "Please provide a file path for submission.")
            return

        self._log_progress(f"Submitting file to Cuckoo: {path}")
        self._set_ui_enabled(False)
        worker = CuckooWorker(self.cuckoo_submitter.submit_for_analysis, {"path": path})
        worker.result_ready.connect(self._handle_submission_result)
        worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        worker.finished.connect(lambda: self._set_ui_enabled(True))
        worker.start()

    def _handle_submission_result(self, task_id_or_error: str) -> None:
        """Handles the result of file submission."""
        if task_id_or_error.startswith("Error"):
            self.set_output(f"<h3><font color='red'>Submission Error:</font></h3><pre>{task_id_or_error}</pre>")
            self._log_progress(f"Submission failed: {task_id_or_error}")
        else:
            self.current_task_id = task_id_or_error
            self.task_id_input.setText(self.current_task_id)
            self.set_output(f"File submitted successfully. Cuckoo Task ID: {self.current_task_id}\n" 
                            f"Use 'Fetch Report' to get results when analysis is complete, or 'Run Full Analysis' for automation.")
            self._log_progress(f"File submitted. Cuckoo Task ID: {self.current_task_id}")

    def _fetch_cuckoo_report(self) -> None:
        """Fetches a Cuckoo report for a given task ID."""
        task_id = self.task_id_input.text()
        if not task_id:
            QMessageBox.warning(self, "Input Error", "Please provide a Cuckoo Task ID.")
            return
        
        self._log_progress(f"Fetching report for Cuckoo Task ID: {task_id}")
        self._set_ui_enabled(False)
        worker = CuckooWorker(self._fetch_and_parse_report_task, {"task_id": task_id, "file_path": self.path_input.text()})
        worker.result_ready.connect(lambda res: self._display_report(res, "Cuckoo Report"))
        worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        worker.finished.connect(lambda: self._set_ui_enabled(True))
        worker.start()

    def _fetch_and_parse_report_task(self, task_id: str, file_path: str) -> Dict[str, Any]:
        """Worker task for fetching and parsing a Cuckoo report."""
        try:
            # Poll status until completed (simulated)
            status = "pending"
            start_time = time.time()
            while status not in ["completed", "failed"] and (time.time() - start_time < 90): # Max 90 seconds wait
                self._log_progress(f"Polling status for task {task_id}: {status}...")
                time.sleep(5)
                status = self.cuckoo_manager.poll_status(task_id)
            
            if status != "completed":
                return {"error": f"Cuckoo analysis for task {task_id} did not complete or failed. Status: {status}"}

            raw_report = self.cuckoo_manager.get_report(task_id)
            parsed_evidence = self.cuckoo_parser.parse_report(raw_report, report_source_path=file_path)
            return parsed_evidence
        except Exception as e:
            self.logger.error(f"Error fetching/parsing Cuckoo report for task {task_id}: {e}")
            return {"error": str(e)}

    def _run_full_cuckoo_analysis(self) -> None:
        """Runs the full analysis pipeline: submit, poll, fetch, and parse."""
        path = self.path_input.text()
        if not path:
            QMessageBox.warning(self, "Input Error", "Please provide a file path for full analysis.")
            return

        self._log_progress(f"Running full Cuckoo analysis pipeline for: {path}")
        self._set_ui_enabled(False)
        worker = CuckooWorker(self.cuckoo_manager.run_analysis, {"path": path}) # This method already returns evidence model
        worker.result_ready.connect(lambda res: self._display_report(res, "Full Cuckoo Analysis"))
        worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        worker.finished.connect(lambda: self._set_ui_enabled(True))
        worker.start()


# Worker thread for Cuckoo operations
class CuckooWorker(QThread):
    result_ready = pyqtSignal(object)
    error_ready = pyqtSignal(str)

    def __init__(self, func: Any, kwargs: Dict[str, Any]) -> None:
        super().__init__()
        self.func = func
        self.kwargs = kwargs

    def run(self) -> None:
        """Executes the given Cuckoo operation function in a separate thread."""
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
    window = CuckooWindow()
    window.show()
    sys.exit(app.exec())
