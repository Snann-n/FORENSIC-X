# ui/case_window.py
import os
import json
import datetime
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTreeWidget, QTreeWidgetItem, QTextEdit, QSplitter,
    QLineEdit, QFormLayout, QComboBox, QInputDialog, QMessageBox
)
from PyQt6.QtCore import Qt
from core.case_manager import case_manager

class CaseWindow(QMainWindow):
    """
    The main window for managing a forensic case. It includes panels
    for case overview, an evidence tree, and analyst notes.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("FORENSIC X - Case Manager")
        self.setGeometry(200, 200, 1200, 800)
        self.setObjectName("CaseWindow")
        
        self.case_manager = case_manager

        self.build_ui()
        self.populate_case_selector()
        self.load_case_data()

    def build_ui(self):
        """Constructs the UI layout and widgets."""
        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)
        main_layout = QVBoxLayout(self.main_widget)

        # --- Top Toolbar ---
        toolbar = QFrame()
        toolbar_layout = QHBoxLayout(toolbar)
        
        toolbar_layout.addWidget(QLabel("Active Case:"))
        self.case_selector = QComboBox()
        self.case_selector.setMinimumWidth(200)
        toolbar_layout.addWidget(self.case_selector)

        btn_open_case = QPushButton("Open Selected Case")
        btn_open_case.clicked.connect(self.open_selected_case)
        toolbar_layout.addWidget(btn_open_case)

        btn_new_case = QPushButton("New Case...")
        btn_new_case.clicked.connect(self.create_new_case)
        toolbar_layout.addWidget(btn_new_case)
        
        toolbar_layout.addStretch()

        btn_refresh = QPushButton("Refresh")
        btn_refresh.clicked.connect(self.load_case_data)
        toolbar_layout.addWidget(btn_refresh)
        main_layout.addWidget(toolbar)

        # --- Main Splitter ---
        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)

        # --- Left Panel: Case Details ---
        details_panel = QFrame()
        details_panel.setObjectName("caseDetailsPanel")
        details_layout = QFormLayout(details_panel)
        details_layout.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        
        self.case_name_label = QLabel("No Case Open")
        self.case_name_label.setObjectName("caseTitle")
        details_layout.addRow(self.case_name_label)
        
        self.date_created_label = QLabel("N/A")
        details_layout.addRow("Date Created:", self.date_created_label)
        
        splitter.addWidget(details_panel)

        # --- Center Panel: Evidence Tree ---
        evidence_panel = QFrame()
        evidence_layout = QVBoxLayout(evidence_panel)
        evidence_layout.addWidget(QLabel("Case Files & Reports"))
        self.evidence_tree = QTreeWidget()
        self.evidence_tree.setHeaderLabels(["Filename", "Size (Bytes)", "Modified Date"])
        evidence_layout.addWidget(self.evidence_tree)
        splitter.addWidget(evidence_panel)

        # --- Right Panel: Analyst Notebook ---
        notebook_panel = QFrame()
        notebook_layout = QVBoxLayout(notebook_panel)
        notebook_layout.addWidget(QLabel("Analyst Notebook"))
        self.notes_view = QTextEdit()
        self.notes_view.setReadOnly(True)
        notebook_layout.addWidget(self.notes_view)

        self.note_input = QTextEdit()
        self.note_input.setFixedHeight(50)
        self.note_input.setPlaceholderText("Add a new note...")
        notebook_layout.addWidget(self.note_input)

        btn_add_note = QPushButton("Add Note")
        btn_add_note.clicked.connect(self.add_note)
        notebook_layout.addWidget(btn_add_note)
        splitter.addWidget(notebook_panel)
        
        splitter.setSizes([300, 500, 400])

    def populate_case_selector(self):
        """Populates the case selector QComboBox with existing cases."""
        self.case_selector.clear()
        cases = self.case_manager.list_cases()
        self.case_selector.addItems(cases)
        
        active_case = self.case_manager.get_active_case_name()
        if active_case in cases:
            self.case_selector.setCurrentText(active_case)

    def create_new_case(self):
        """Opens a dialog to create a new case."""
        case_name, ok = QInputDialog.getText(self, "Create New Case", "Enter Case Name (no spaces or special characters):")
        if ok and case_name:
            success, message = self.case_manager.create_case(case_name)
            if success:
                QMessageBox.information(self, "Success", f"Case '{case_name}' created successfully.")
                self.populate_case_selector()
                self.case_manager.open_case(case_name)
                self.load_case_data()
            else:
                QMessageBox.warning(self, "Error", message)

    def open_selected_case(self):
        """Opens the case selected in the QComboBox."""
        selected_case = self.case_selector.currentText()
        if not selected_case:
            QMessageBox.warning(self, "No Case Selected", "Please select a case to open.")
            return
            
        if self.case_manager.open_case(selected_case):
            self.load_case_data()
            QMessageBox.information(self, "Case Opened", f"Active case is now '{selected_case}'.")
        else:
            QMessageBox.warning(self, "Error", f"Could not open case '{selected_case}'.")

    def load_case_data(self):
        """Populates the UI with data from the currently active case."""
        self.evidence_tree.clear()
        self.notes_view.clear()

        active_case_name = self.case_manager.get_active_case_name()
        if not active_case_name:
            self.case_name_label.setText("No Case Open")
            self.date_created_label.setText("N/A")
            return
            
        case_path = self.case_manager.get_active_case_path()
        metadata_path = os.path.join(case_path, 'case_metadata.json')

        # Load metadata and notes
        try:
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
            self.case_name_label.setText(metadata.get("case_name", "Unknown Case"))
            created_at_iso = metadata.get("created_at")
            if created_at_iso:
                dt_obj = datetime.datetime.fromisoformat(created_at_iso)
                self.date_created_label.setText(dt_obj.strftime("%Y-%m-%d %H:%M:%S"))
            else:
                self.date_created_label.setText("N/A")
            
            self.notes_view.setText(metadata.get("notes", ""))

        except (FileNotFoundError, json.JSONDecodeError) as e:
            self.case_name_label.setText(f"Error loading {active_case_name}")
            self.notes_view.setText(f"Could not load case metadata: {e}")
        
        # Load evidence tree (files in the case directory)
        for filename in os.listdir(case_path):
            file_path = os.path.join(case_path, filename)
            if os.path.isfile(file_path):
                try:
                    stat = os.stat(file_path)
                    item = QTreeWidgetItem([
                        filename, 
                        str(stat.st_size), 
                        datetime.datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                    ])
                    self.evidence_tree.addTopLevelItem(item)
                except Exception as e:
                    print(f"Could not stat file {file_path}: {e}")

        self.evidence_tree.resizeColumnToContents(0)
        self.evidence_tree.resizeColumnToContents(1)

    def add_note(self):
        """Adds a new note from the input to the case's metadata file."""
        if not self.case_manager.get_active_case_name():
            QMessageBox.warning(self, "No Active Case", "Please create or open a case before adding notes.")
            return

        new_note_text = self.note_input.toPlainText().strip()
        if not new_note_text:
            return

        case_path = self.case_manager.get_active_case_path()
        metadata_path = os.path.join(case_path, 'case_metadata.json')
        
        try:
            with open(metadata_path, 'r+') as f:
                metadata = json.load(f)
                
                timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                metadata['notes'] += f"\n\n---\n[{timestamp}]\n{new_note_text}"
                
                f.seek(0)
                json.dump(metadata, f, indent=4)
                f.truncate()
            
            self.load_case_data()
            self.note_input.clear()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to save note: {e}")