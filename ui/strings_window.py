# ui/strings_window.py
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QCheckBox, QFileDialog, QLineEdit, QSpinBox, QLabel
from .base_tool_window import BaseToolWindow
import os
import subprocess
from PyQt6.QtCore import QThread, pyqtSignal
from core.utils import get_project_root

class StringsWindow(BaseToolWindow):
    def __init__(self, parent=None):
        super().__init__("Strings", parent)
        
        # --- UI Elements ---
        control_layout = QHBoxLayout()
        
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("Select a file or directory...")
        control_layout.addWidget(self.path_input)
        
        browse_button = QPushButton("Browse...")
        browse_button.clicked.connect(self.browse_path)
        control_layout.addWidget(browse_button)
        
        self.min_length_label = QLabel("Min Length:")
        control_layout.addWidget(self.min_length_label)

        self.min_length_spinbox = QSpinBox()
        self.min_length_spinbox.setMinimum(1)
        self.min_length_spinbox.setValue(3)
        control_layout.addWidget(self.min_length_spinbox)
        
        self.ascii_checkbox = QCheckBox("-a (ASCII)")
        control_layout.addWidget(self.ascii_checkbox)
        
        self.unicode_checkbox = QCheckBox("-u (Unicode)")
        control_layout.addWidget(self.unicode_checkbox)
        
        self.recurse_checkbox = QCheckBox("-s (Recurse)")
        control_layout.addWidget(self.recurse_checkbox)
        
        run_button = QPushButton("Run Strings")
        run_button.clicked.connect(self.run_strings)
        control_layout.addWidget(run_button)
        
        self.main_layout.insertLayout(1, control_layout)

    def browse_path(self):
        # Allow selecting either a file or a directory
        path, _ = QFileDialog.getOpenFileName(self, "Select File or Directory", "")
        if path:
            self.path_input.setText(path)

    def run_strings(self):
        target_path = self.path_input.text()
        if not target_path:
            self.set_output("Please select a file or directory.")
            return

        root_dir = get_project_root()
        sysinternals_path = os.path.join(root_dir, "SysinternalsSuite")
        tool_path = os.path.join(sysinternals_path, "strings.exe")

        if not os.path.exists(tool_path):
            self.set_output(f"<b>[ERROR]</b> Strings tool not found at '{tool_path}'.")
            return

        self.set_output(f"Running Strings on: {target_path}\n\n")

        args = [tool_path, "-accepteula"]
        args.extend(["-n", str(self.min_length_spinbox.value())])

        if self.ascii_checkbox.isChecked():
            args.append("-a")
        if self.unicode_checkbox.isChecked():
            args.append("-u")
        if self.recurse_checkbox.isChecked():
            args.append("-s")
        
        args.append(target_path)
        
        # --- Worker Thread for Strings ---
        class StringsWorker(QThread):
            result_ready = pyqtSignal(str)

            def __init__(self, command_args):
                super().__init__()
                self.command_args = command_args

            def run(self):
                try:
                    result = subprocess.run(self.command_args, capture_output=True, text=True, check=True)
                    self.result_ready.emit(result.stdout)
                except subprocess.CalledProcessError as e:
                    self.result_ready.emit(f"Error running strings:\n{e.stdout}\n{e.stderr}")
                except Exception as e:
                    self.result_ready.emit(f"An unexpected error occurred: {e}")

        self.worker = StringsWorker(args)
        self.worker.result_ready.connect(lambda text: self.set_output(self.output_view.toPlainText() + text))
        self.worker.start()

