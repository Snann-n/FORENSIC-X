# ui/volatility_window.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QTableWidget, QTableWidgetItem, QMessageBox, QHeaderView, QFileDialog, QAbstractItemView,
    QTabWidget
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from .base_tool_window import BaseToolWindow
from tools.sift.volatility_wrapper import VolatilityWrapper
from .workers import SIFTWorker # Import SIFTWorker

class VolatilityWindow(BaseToolWindow):
    def __init__(self, parent=None):
        super().__init__("Memory Forensics (Volatility)", parent)
        self.volatility_wrapper = VolatilityWrapper()

        # Input for memory image path
        image_path_layout = QHBoxLayout()
        self.memory_image_path_input = QLineEdit()
        self.memory_image_path_input.setPlaceholderText("Enter absolute path to memory image on SIFT VM (e.g., /cases/memdump.raw)")
        image_path_layout.addWidget(self.memory_image_path_input)

        browse_image_button = QPushButton("Browse...")
        browse_image_button.setToolTip("Remote file browsing is not yet implemented.")
        browse_image_button.setEnabled(False)
        image_path_layout.addWidget(browse_image_button)

        load_image_button = QPushButton("Load Image")
        load_image_button.clicked.connect(self.load_image)
        image_path_layout.addWidget(load_image_button)
        self.main_layout.insertLayout(1, image_path_layout)

        # Control buttons
        control_buttons_layout = QHBoxLayout()
        self.list_processes_button = QPushButton("List Processes (pslist)")
        self.list_processes_button.clicked.connect(self.list_processes)
        control_buttons_layout.addWidget(self.list_processes_button)
        
        self.netscan_button = QPushButton("Scan Network (netscan)")
        self.netscan_button.clicked.connect(self.scan_network)
        control_buttons_layout.addWidget(self.netscan_button)

        self.run_timeliner_button = QPushButton("Run Timeliner")
        self.run_timeliner_button.clicked.connect(self.run_timeliner)
        control_buttons_layout.addWidget(self.run_timeliner_button)
        
        self.main_layout.insertLayout(2, control_buttons_layout)

        # Tab widget for different views
        self.tabs = QTabWidget()
        self.main_layout.addWidget(self.tabs)

        # Process Table
        self.process_table = QTableWidget()
        self.process_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabs.addTab(self.process_table, "Processes")
        
        # Network Table
        self.network_table = QTableWidget()
        self.network_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabs.addTab(self.network_table, "Network Connections")


    def load_image(self):
        memory_image_path = self.memory_image_path_input.text()
        if not memory_image_path:
            QMessageBox.warning(self, "Input Error", "Please provide a path to the memory image on the SIFT VM.")
            return
        self.set_output(f"Memory image path set to: {memory_image_path}\nReady to run Volatility plugins.")

    def list_processes(self):
        memory_image_path = self.memory_image_path_input.text()
        if not memory_image_path:
            QMessageBox.warning(self, "Input Error", "Please provide a path to the memory image on the SIFT VM.")
            return

        self.set_output("Listing processes (pslist)...\n")
        self.process_table.clear()
        self.tabs.setCurrentWidget(self.process_table)

        self.worker = SIFTWorker(self.volatility_wrapper.list_processes, {"memory_image_path": memory_image_path})
        self.worker.result_ready.connect(self.display_processes)
        self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        self.worker.start()

    def display_processes(self, result):
        if isinstance(result, dict) and "error" in result:
            self.set_output(f"[VOLATILITY ERROR] {result['error']}")
            return

        if not result or not isinstance(result, list):
            self.set_output("No processes found or error parsing pslist output.")
            return

        self.set_output("Processes listed successfully.\n")
        
        headers = list(result[0].keys()) if result else []
        self.process_table.setColumnCount(len(headers))
        self.process_table.setHorizontalHeaderLabels(headers)
        self.process_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.process_table.setRowCount(len(result))
        for row_idx, process in enumerate(result):
            for col_idx, header in enumerate(headers):
                item = QTableWidgetItem(str(process.get(header, 'N/A')))
                self.process_table.setItem(row_idx, col_idx, item)

    def scan_network(self):
        memory_image_path = self.memory_image_path_input.text()
        if not memory_image_path:
            QMessageBox.warning(self, "Input Error", "Please provide a path to the memory image on the SIFT VM.")
            return

        self.set_output("Scanning network connections (netscan)...\n")
        self.network_table.clear()
        self.tabs.setCurrentWidget(self.network_table)

        self.worker = SIFTWorker(self.volatility_wrapper.netscan, {"memory_image_path": memory_image_path})
        self.worker.result_ready.connect(self.display_network_connections)
        self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        self.worker.start()

    def display_network_connections(self, result):
        if isinstance(result, dict) and "error" in result:
            self.set_output(f"[VOLATILITY ERROR] {result['error']}")
            return

        if not result or not isinstance(result, list):
            self.set_output("No network connections found or error parsing netscan output.")
            return

        self.set_output("Network connections scanned successfully.\n")
        
        headers = list(result[0].keys()) if result else []
        self.network_table.setColumnCount(len(headers))
        self.network_table.setHorizontalHeaderLabels(headers)
        self.network_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.network_table.setRowCount(len(result))
        for row_idx, conn in enumerate(result):
            for col_idx, header in enumerate(headers):
                item = QTableWidgetItem(str(conn.get(header, 'N/A')))
                self.network_table.setItem(row_idx, col_idx, item)

    def run_timeliner(self):
        memory_image_path = self.memory_image_path_input.text()
        if not memory_image_path:
            QMessageBox.warning(self, "Input Error", "Please provide a path to the memory image on the SIFT VM.")
            return

        self.set_output("Running Volatility's timeliner plugin...\nThis may take a few minutes.\n")
        self.worker = SIFTWorker(self.volatility_wrapper.run_timeliner, {"memory_image_path": memory_image_path})
        self.worker.result_ready.connect(lambda result: self.set_output(f"--- Volatility Timeliner Output ---\n{result}"))
        self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        self.worker.start()