# ui/plaso_window.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QFileDialog, QMessageBox, QLabel
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from .base_tool_window import BaseToolWindow
from tools.sift.plaso_wrapper import PlasoWrapper
from .workers import SIFTWorker # Import SIFTWorker

class PlasoWindow(BaseToolWindow):
    def __init__(self, parent=None):
        super().__init__("Timeline Builder (Plaso)", parent)
        self.plaso_wrapper = PlasoWrapper()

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
        self.output_path_input.setPlaceholderText("Enter absolute path for output .plaso file on SIFT VM")
        output_path_layout.addWidget(self.output_path_input)
        self.main_layout.insertLayout(2, output_path_layout)
        
        # Control buttons
        control_buttons_layout = QHBoxLayout()
        self.create_timeline_button = QPushButton("Create Timeline")
        self.create_timeline_button.clicked.connect(self.create_timeline)
        control_buttons_layout.addWidget(self.create_timeline_button)

        self.parse_timeline_button = QPushButton("Parse Timeline")
        self.parse_timeline_button.clicked.connect(self.parse_timeline)
        control_buttons_layout.addWidget(self.parse_timeline_button)
        self.main_layout.insertLayout(3, control_buttons_layout)

    def create_timeline(self):
        evidence_path = self.evidence_path_input.text()
        output_path = self.output_path_input.text()

        if not evidence_path or not output_path:
            QMessageBox.warning(self, "Input Error", "Please provide absolute paths for both the evidence and the output Plaso file on the SIFT VM.")
            return

        self.set_output(f"Creating timeline for '{evidence_path}'...\nThis may take a long time.\n")
        self.worker = SIFTWorker(self.plaso_wrapper.create_timeline, {"evidence_path": evidence_path, "output_path": output_path})
        self.worker.result_ready.connect(lambda result: self.set_output(f"--- log2timeline.py Output ---\n{result}"))
        self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        self.worker.start()

    def parse_timeline(self):
        plaso_storage_file = self.output_path_input.text()

        if not plaso_storage_file:
            QMessageBox.warning(self, "Input Error", "Please provide the path to the Plaso storage file on the SIFT VM.")
            return

        self.set_output(f"Parsing timeline from '{plaso_storage_file}'...\n")
        self.worker = SIFTWorker(self.plaso_wrapper.parse_timeline, {"plaso_storage_file": plaso_storage_file})
        self.worker.result_ready.connect(lambda result: self.set_output(f"--- psteal.py Output ---\n{result}"))
        self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        self.worker.start()