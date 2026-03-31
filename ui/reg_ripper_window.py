# ui/reg_ripper_window.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QTextEdit, QFileDialog, QComboBox, QMessageBox, QLabel
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from .base_tool_window import BaseToolWindow
from tools.sift.reg_ripper_wrapper import RegRipperWrapper
from .workers import SIFTWorker # Import SIFTWorker
import os

class RegRipperWindow(BaseToolWindow):
    def __init__(self, parent=None):
        super().__init__("Registry Analyzer (RegRipper)", parent)
        self.reg_ripper_wrapper = RegRipperWrapper()

        # Input for hive path
        hive_path_layout = QHBoxLayout()
        self.hive_path_input = QLineEdit()
        self.hive_path_input.setPlaceholderText("Enter absolute path to hive on SIFT VM (e.g., /cases/SYSTEM)")
        hive_path_layout.addWidget(self.hive_path_input)

        browse_hive_button = QPushButton("Browse...")
        browse_hive_button.setToolTip("Remote file browsing is not yet implemented.")
        browse_hive_button.setEnabled(False)
        hive_path_layout.addWidget(browse_hive_button)
        self.main_layout.insertLayout(1, hive_path_layout)

        # Plugin selection
        plugin_layout = QHBoxLayout()
        plugin_layout.addWidget(QLabel("Select Plugin:"))
        self.plugin_combobox = QComboBox()
        self.plugin_combobox.addItem("List all plugins") # Default option
        # Populate with actual plugins later
        plugin_layout.addWidget(self.plugin_combobox)

        refresh_plugins_button = QPushButton("Refresh Plugins")
        refresh_plugins_button.clicked.connect(self.refresh_plugins)
        plugin_layout.addWidget(refresh_plugins_button)
        self.main_layout.insertLayout(2, plugin_layout)

        # Control buttons
        control_buttons_layout = QHBoxLayout()
        self.run_plugin_button = QPushButton("Run Plugin")
        self.run_plugin_button.clicked.connect(self.run_plugin)
        control_buttons_layout.addWidget(self.run_plugin_button)
        self.main_layout.insertLayout(3, control_buttons_layout)

        # Output Text Edit (inherits from BaseToolWindow.output_view)
        # self.output_view is already part of BaseToolWindow

    def refresh_plugins(self):
        self.set_output("Fetching RegRipper plugins from SIFT VM...\n")
        self.plugin_combobox.clear()
        self.plugin_combobox.addItem("List all plugins") # Keep default option
        
        self.worker = SIFTWorker(self.reg_ripper_wrapper.list_plugins, {})
        self.worker.result_ready.connect(self.populate_plugins)
        self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        self.worker.start()

    def populate_plugins(self, plugins):
        if isinstance(plugins, dict) and "error" in plugins:
            self.set_output(f"[REGRIPPER ERROR] {plugins['error']}")
            return

        if plugins and isinstance(plugins, list):
            self.plugin_combobox.addItems(plugins)
            self.set_output(f"Loaded {len(plugins)} RegRipper plugins.")
        else:
            self.set_output(f"No RegRipper plugins found or error occurred: {plugins}")

    def run_plugin(self):
        hive_path = self.hive_path_input.text()
        plugin_name = self.plugin_combobox.currentText()

        if not hive_path:
            QMessageBox.warning(self, "Input Error", "Please provide a path to the registry hive on the SIFT VM.")
            return

        if plugin_name == "List all plugins":
            QMessageBox.warning(self, "Input Error", "Please select a specific plugin to run, or refresh plugins.")
            return

        self.set_output(f"Running RegRipper plugin '{plugin_name}' on hive '{hive_path}'...\n")
        self.worker = SIFTWorker(
            self.reg_ripper_wrapper.run_plugin,
            {"plugin_name": plugin_name, "hive_path": hive_path}
        )
        self.worker.result_ready.connect(lambda result: self.set_output(f"--- RegRipper Output for {plugin_name} ---\n{result}"))
        self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        self.worker.start()