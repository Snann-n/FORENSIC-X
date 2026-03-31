# ui/sleuthkit_window.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QTextEdit, QFileDialog, QTreeWidget, QTreeWidgetItem, QMessageBox, QSplitter
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from .base_tool_window import BaseToolWindow
from tools.sift.sleuthkit_wrapper import SleuthkitWrapper
from .workers import SIFTWorker # Import SIFTWorker
import os

class SleuthkitWindow(BaseToolWindow):
    def __init__(self, parent=None):
        super().__init__("Disk Analysis (SleuthKit)", parent)
        self.sleuthkit_wrapper = SleuthkitWrapper()

        # Input for image path
        image_path_layout = QHBoxLayout()
        self.image_path_input = QLineEdit()
        self.image_path_input.setPlaceholderText("Enter absolute path to disk image on SIFT VM (e.g., /cases/evidence.dd)")
        image_path_layout.addWidget(self.image_path_input)

        browse_image_button = QPushButton("Browse...")
        browse_image_button.setToolTip("Remote file browsing is not yet implemented.")
        browse_image_button.setEnabled(False)
        image_path_layout.addWidget(browse_image_button)

        load_image_button = QPushButton("Load Image")
        load_image_button.clicked.connect(self.load_image)
        image_path_layout.addWidget(load_image_button)
        self.main_layout.insertLayout(1, image_path_layout) # Insert after title bar

        # Splitter for file system tree and output
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # File System Tree View
        self.fs_tree = QTreeWidget()
        self.fs_tree.setHeaderLabels(["Name", "Type", "Size", "Inode"])
        self.fs_tree.itemDoubleClicked.connect(self.on_tree_item_double_clicked)
        self.splitter.addWidget(self.fs_tree)

        # Output Text Edit (inherits from BaseToolWindow.output_view)
        self.splitter.addWidget(self.output_view) # Use the existing output_view

        self.main_layout.insertWidget(2, self.splitter) # Insert splitter after image path input

        # Control buttons
        control_buttons_layout = QHBoxLayout()
        self.mmls_button = QPushButton("List Partitions (mmls)")
        self.mmls_button.clicked.connect(self.list_partitions)
        control_buttons_layout.addWidget(self.mmls_button)

        self.fsstat_button = QPushButton("Filesystem Details (fsstat)")
        self.fsstat_button.clicked.connect(self.list_filesystem_details)
        control_buttons_layout.addWidget(self.fsstat_button)

        self.recover_button = QPushButton("Recover Deleted (tsk_recover)")
        self.recover_button.clicked.connect(self.recover_deleted)
        control_buttons_layout.addWidget(self.recover_button)
        self.main_layout.insertLayout(3, control_buttons_layout) # Insert after splitter

    def load_image(self):
        image_path = self.image_path_input.text()
        if not image_path:
            QMessageBox.warning(self, "Input Error", "Please provide a path to the disk image on the SIFT VM.")
            return

        # Clear previous results
        self.fs_tree.clear()
        self.output_view.clear()
        self.set_output("Attempting to load image and list root filesystem...\n")

        self.worker = SIFTWorker(
            self.sleuthkit_wrapper.list_filesystem,
            {"image_path": image_path, "inode": "root"}
        )
        self.worker.result_ready.connect(self.display_filesystem_tree)
        self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        self.worker.start()

    def display_filesystem_tree(self, result):
        self.set_output("Filesystem loaded.\n")
        # result is expected to be a structured list of files/dirs
        if isinstance(result, list):
            for item in result:
                q_item = QTreeWidgetItem(self.fs_tree)
                q_item.setText(0, item.get("name", "N/A"))
                q_item.setText(1, item.get("type", "N/A"))
                q_item.setText(2, str(item.get("size", "N/A")))
                q_item.setText(3, item.get("inode", "N/A") )
                q_item.setData(0, Qt.ItemDataRole.UserRole, item) # Store full item data
            self.fs_tree.expandAll()
        else:
            self.set_output(f"Error loading filesystem: {result}")

    def on_tree_item_double_clicked(self, item, column):
        item_data = item.data(0, Qt.ItemDataRole.UserRole)
        image_path = self.image_path_input.text()

        if item_data and image_path:
            if item_data.get("type") == "dir":
                self.set_output(f"Listing contents of directory: {item_data['name']} (Inode: {item_data['inode']})\n")
                self.worker = SIFTWorker(
                    self.sleuthkit_wrapper.list_filesystem,
                    {"image_path": image_path, "inode": item_data["inode"]}
                )
                self.worker.result_ready.connect(lambda res: self.update_filesystem_tree(item, res))
                self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
                self.worker.start()
            elif item_data.get("type") == "file":
                self.set_output(f"Extracting content of file: {item_data['name']} (Inode: {item_data['inode']})\n")
                self.worker = SIFTWorker(
                    self.sleuthkit_wrapper.extract_file,
                    {"image_path": image_path, "inode": item_data["inode"]}
                )
                self.worker.result_ready.connect(lambda content: self.set_output(f"--- Content of {item_data['name']} ---\n{content}"))
                self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
                self.worker.start()

    def update_filesystem_tree(self, parent_item, result):
        parent_item.takeChildren() # Clear existing children if any
        if isinstance(result, list):
            for item in result:
                q_item = QTreeWidgetItem(parent_item)
                q_item.setText(0, item.get("name", "N/A"))
                q_item.setText(1, item.get("type", "N/A") )
                q_item.setText(2, str(item.get("size", "N/A")) )
                q_item.setText(3, item.get("inode", "N/A") )
                q_item.setData(0, Qt.ItemDataRole.UserRole, item)
            parent_item.setExpanded(True)
        else:
            self.set_output(f"Error updating filesystem tree: {result}")

    def list_partitions(self):
        image_path = self.image_path_input.text()
        if not image_path:
            QMessageBox.warning(self, "Input Error", "Please provide a path to the disk image on the SIFT VM.")
            return

        self.set_output("Listing partitions (mmls)...\n")
        self.worker = SIFTWorker(self.sleuthkit_wrapper.list_partitions, {"image_path": image_path})
        self.worker.result_ready.connect(lambda result: self.set_output(f"--- mmls Output ---\n{result}"))
        self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        self.worker.start()

    def list_filesystem_details(self):
        image_path = self.image_path_input.text()
        if not image_path:
            QMessageBox.warning(self, "Input Error", "Please provide a path to the disk image on the SIFT VM.")
            return

        self.set_output("Listing filesystem details (fsstat)...")
        self.worker = SIFTWorker(self.sleuthkit_wrapper.list_filesystem_details, {"image_path": image_path})
        self.worker.result_ready.connect(lambda result: self.set_output(f"--- fsstat Output ---\n{result}"))
        self.worker.error_ready.connect(lambda msg: self.set_output(f"[ERROR] {msg}"))
        self.worker.start()

    def recover_deleted(self):
        image_path = self.image_path_input.text()
        if not image_path:
            QMessageBox.warning(self, "Input Error", "Please provide a path to the disk image on the SIFT VM.")
            return

        # For tsk_recover, we need more input (e.g., inode to recover, output directory)
        # This is a placeholder for a more complex interaction.
        QMessageBox.information(self, "Feature Not Fully Implemented", "Deleted file recovery requires further input for inode and output path.")
        self.set_output("Feature: Recover Deleted (tsk_recover) - Requires more detailed input.")