from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QCheckBox, QFileDialog, QLineEdit, QLabel
from .base_tool_window import BaseToolWindow
import os
import subprocess
from PyQt6.QtCore import QThread, pyqtSignal, Qt
import csv
import io
from core.utils import get_project_root

class SigcheckWindow(BaseToolWindow):
    def __init__(self, parent=None):
        super().__init__("Sigcheck", parent)
        
        # --- UI Elements ---
        control_layout = QHBoxLayout()
        
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("Select a file or directory...")
        control_layout.addWidget(self.path_input)
        
        browse_button = QPushButton("Browse...")
        browse_button.clicked.connect(self.browse_path)
        control_layout.addWidget(browse_button)
        
        self.hash_checkbox = QCheckBox("-h (Hashes)")
        control_layout.addWidget(self.hash_checkbox)
        
        self.signature_checkbox = QCheckBox("-i (Signature)")
        control_layout.addWidget(self.signature_checkbox)
        
        self.scan_executables_checkbox = QCheckBox("-e (Executables Only)")
        control_layout.addWidget(self.scan_executables_checkbox)
        
        self.csv_checkbox = QCheckBox("-c (CSV Output)")
        self.csv_checkbox.stateChanged.connect(self.toggle_parse_button_visibility)
        control_layout.addWidget(self.csv_checkbox)

        self.parse_button = QPushButton("Parse CSV Output")
        self.parse_button.clicked.connect(self.parse_csv_output)
        self.parse_button.setVisible(False) # Initially hidden
        control_layout.addWidget(self.parse_button)
        
        run_button = QPushButton("Run Sigcheck")
        run_button.clicked.connect(self.run_sigcheck)
        control_layout.addWidget(run_button)
        
        self.main_layout.insertLayout(1, control_layout)

    def toggle_parse_button_visibility(self, state):
        self.parse_button.setVisible(state == Qt.CheckState.Checked)

    def browse_path(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select File or Directory", "")
        if path:
            self.path_input.setText(path)

    def parse_csv_output(self):
        raw_output = self.output_view.toPlainText()
        if not raw_output:
            self.set_output("No output to parse.")
            return

        # Use StringIO to treat the string as a file
        f = io.StringIO(raw_output)
        reader = csv.reader(f)
        
        parsed_data = []
        try:
            for i, row in enumerate(reader):
                if i == 0: # Skip header for now, or process specially
                    parsed_data.append([f"<b>{header}</b>" for header in row]) # Format header
                else:
                    parsed_data.append(row)
        except csv.Error as e:
            self.set_output(f"Error parsing CSV: {e}\n\n{raw_output}")
            return

        if not parsed_data:
            self.set_output("No CSV data found in output.")
            return

        # Format as a simple HTML table for QTextEdit
        html_table = "<table border='1' cellpadding='5' cellspacing='0'>"
        for row in parsed_data:
            html_table += "<tr>"
            for i, cell in enumerate(row):
                # Simple heuristic to make columns wider based on content
                width_style = ""
                if i == 0: # File Name
                    width_style = "min-width: 250px;"
                elif i == 1: # Publisher
                    width_style = "min-width: 150px;"
                elif i == 2: # Product
                    width_style = "min-width: 150px;"
                elif i == 3: # Version
                    width_style = "min-width: 100px;"
                
                html_table += f"<td style='{width_style}'>{cell}</td>"
            html_table += "</tr>"
        html_table += "</table>"
        
        self.set_output(html_table)

    def run_sigcheck(self):
        target_path = self.path_input.text()
        if not target_path:
            self.set_output("Please select a file or directory.")
            return

        root_dir = get_project_root()
        sysinternals_path = os.path.join(root_dir, "SysinternalsSuite")
        tool_path = os.path.join(sysinternals_path, "sigcheck.exe")

        if not os.path.exists(tool_path):
            self.set_output(f"<b>[ERROR]</b> Sigcheck tool not found at '{tool_path}'.")
            return

        self.set_output(f"Running Sigcheck on: {target_path}\n\n")

        args = [tool_path, "-accepteula"]
        if self.hash_checkbox.isChecked():
            args.append("-h")
        if self.signature_checkbox.isChecked():
            args.append("-i")
        if self.scan_executables_checkbox.isChecked():
            args.append("-e")
        if self.csv_checkbox.isChecked():
            args.append("-c")
        
        args.append(target_path)
        
        class SigcheckWorker(QThread):
            result_ready = pyqtSignal(str)

            def __init__(self, command_args):
                super().__init__()
                self.command_args = command_args

            def run(self):
                try:
                    result = subprocess.run(self.command_args, capture_output=True, text=True, check=True)
                    self.result_ready.emit(result.stdout)
                except subprocess.CalledProcessError as e:
                    self.result_ready.emit(f"Error running sigcheck:\n{e.stdout}\n{e.stderr}")
                except Exception as e:
                    self.result_ready.emit(f"An unexpected error occurred: {e}")

        self.worker = SigcheckWorker(args)
        self.worker.result_ready.connect(lambda text: self.set_output(self.output_view.toPlainText() + text))
        self.worker.start()

