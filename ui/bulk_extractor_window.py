# ui/bulk_extractor_window.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QFileDialog, QMessageBox, QCheckBox, QLabel
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from .base_tool_window import BaseToolWindow
from tools.sift.bulk_extractor_wrapper import BulkExtractorWrapper
from .workers import SIFTWorker # Import SIFTWorker

class BulkExtractorWindow(BaseToolWindow):
    def __init__(self, parent=None):
        super().__init__("Artifact Extractor (BulkExtractor)", parent)
        self.bulk_extractor_wrapper = BulkExtractorWrapper()

        # Input for evidence path
        evidence_path_layout = QHBoxLayout()
        self.evidence_path_input = QLineEdit()
        self.evidence_path_input.setPlaceholderText("Enter absolute path to evidence on SIFT VM (e.g., /cases/image.dd)")
        evidence_path_layout.addWidget(self.evidence_path_input)

        browse_evidence_button = QPushButton("Browse...")
        browse_evidence_button.setToolTip("Remote file browsing is not yet implemented.")
        browse_evidence_button.setEnabled(False) # Disabled to prevent confusion
        evidence_path_layout.addWidget(browse_evidence_button)
        self.main_layout.insertLayout(1, evidence_path_layout)

        # Input for output path
        output_path_layout = QHBoxLayout()
        self.output_path_input = QLineEdit()
        self.output_path_input.setPlaceholderText("Enter absolute path for output directory on SIFT VM")
        output_path_layout.addWidget(self.output_path_input)
        self.main_layout.insertLayout(2, output_path_layout)
        
        # Checkboxes for extraction types
        checkbox_layout = QHBoxLayout()
        self.all_checkbox = QCheckBox("All")
        self.all_checkbox.setChecked(True)
        checkbox_layout.addWidget(self.all_checkbox)
        self.strings_checkbox = QCheckBox("Strings")
        checkbox_layout.addWidget(self.strings_checkbox)
        self.urls_checkbox = QCheckBox("URLs")
        checkbox_layout.addWidget(self.urls_checkbox)
        self.cc_checkbox = QCheckBox("Credit Card Numbers")
        checkbox_layout.addWidget(self.cc_checkbox)
        self.base64_checkbox = QCheckBox("Base64")
        checkbox_layout.addWidget(self.base64_checkbox)
        self.main_layout.insertLayout(3, checkbox_layout)

        # Control buttons
        control_buttons_layout = QHBoxLayout()
        self.run_button = QPushButton("Run Bulk Extractor")
        self.run_button.clicked.connect(self.run_bulk_extractor)
        control_buttons_layout.addWidget(self.run_button)
        self.main_layout.insertLayout(4, control_buttons_layout)

    def run_bulk_extractor(self):
        evidence_path = self.evidence_path_input.text()
        output_directory = self.output_path_input.text()

        if not evidence_path or not output_directory:
            QMessageBox.warning(self, "Input Error", "Please provide absolute paths for both the evidence and the output directory on the SIFT VM.")
            return

        self.set_output(f"Running Bulk Extractor on '{evidence_path}'...\nOutput will be saved to '{output_directory}' on the SIFT VM.\n")
        self.worker = SIFTWorker(self.bulk_extractor_wrapper.extract_all, {"evidence_path": evidence_path, "output_directory": output_directory})
        self.worker.result_ready.connect(lambda result: self.set_output(f"--- Bulk Extractor Output ---\n{result}"))
        self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        self.worker.start()