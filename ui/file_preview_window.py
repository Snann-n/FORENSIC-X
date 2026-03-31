# ui/file_preview_window.py
"""
Provides a Unified Forensic File Previewer to inspect various file types
such as text, hex, images, PDFs, and SQLite databases within a single interface.
"""
import os
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTabWidget, QTextEdit,
    QFileDialog, QScrollArea, QMessageBox, QPushButton # Added missing imports
)
from PyQt6.QtGui import QPixmap, QFont
from PyQt6.QtCore import Qt

# TODO: Add more robust libraries for parsing complex formats.
# For now, we'll use standard libraries where possible.
try:
    from PIL import Image
    import PyPDF2
    import sqlite3
except ImportError as e:
    print(f"File Previewer missing dependencies: {e}. Some features will be disabled.")
    # Create dummy classes if dependencies are missing
    Image = None
    PyPDF2 = None
    sqlite3 = None

class FilePreviewWindow(QMainWindow):
    """
    A standalone window for previewing various file formats relevant to
    digital forensics investigations.
    """
    def __init__(self, file_path=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("FORENSIC X - Unified File Previewer")
        self.setGeometry(250, 250, 1000, 700)
        self.setObjectName("FilePreviewWindow")
        self.current_file_path = file_path

        self.build_ui()
        if self.current_file_path:
            self.load_file(self.current_file_path)

    def build_ui(self):
        """Constructs the UI layout."""
        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)
        main_layout = QVBoxLayout(self.main_widget)

        # --- Toolbar ---
        toolbar_layout = QHBoxLayout()
        self.file_label = QLabel("No file loaded.")
        self.file_label.setObjectName("filePathLabel")
        toolbar_layout.addWidget(self.file_label)
        toolbar_layout.addStretch()
        btn_open_file = QPushButton("Open File...")
        btn_open_file.clicked.connect(self.open_file_dialog)
        toolbar_layout.addWidget(btn_open_file)
        main_layout.addLayout(toolbar_layout)

        # --- Tabbed Views ---
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

    def open_file_dialog(self):
        """Opens a dialog to select a file for previewing."""
        path, _ = QFileDialog.getOpenFileName(self, "Open File", "", "All Files (*)")
        if path:
            self.load_file(path)

    def load_file(self, file_path):
        """
        Loads a file and populates the relevant preview tabs based on its type.
        
        Args:
            file_path (str): The absolute path to the file.
        """
        self.current_file_path = file_path
        self.file_label.setText(file_path)
        self.tab_widget.clear() # Clear previous file's tabs

        if not os.path.exists(file_path):
            self.add_error_tab("File not found.")
            return

        try:
            # --- Text Tab ---
            self.add_text_tab()
            
            # --- Hex Tab ---
            self.add_hex_tab()
            
            # --- Image Tab ---
            if Image and self.current_file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif')):
                self.add_image_tab()

            # --- PDF Tab ---
            if PyPDF2 and self.current_file_path.lower().endswith('.pdf'):
                self.add_pdf_tab()

            # --- SQLite Tab ---
            if sqlite3 and self.current_file_path.lower().endswith(('.db', '.sqlite', '.sqlite3')):
                self.add_sqlite_tab()

        except Exception as e:
            self.add_error_tab(f"An unexpected error occurred while loading the file:\n{e}")

    def add_text_tab(self):
        """Adds a tab with a plain text view of the file."""
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        try:
            with open(self.current_file_path, 'r', errors='ignore') as f:
                text_edit.setText(f.read())
        except Exception as e:
            text_edit.setText(f"Could not read file as text:\n{e}")
        self.tab_widget.addTab(text_edit, "Text")

    def add_hex_tab(self):
        """Adds a tab with a hex dump view of the file."""
        hex_edit = QTextEdit()
        hex_edit.setReadOnly(True)
        hex_edit.setFont(QFont("Courier New", 10))
        try:
            with open(self.current_file_path, 'rb') as f:
                content = f.read()
                hex_representation = self.bytes_to_hex_view(content)
                hex_edit.setText(hex_representation)
        except Exception as e:
            hex_edit.setText(f"Could not read file as binary:\n{e}")
        self.tab_widget.addTab(hex_edit, "Hex")

    def add_image_tab(self):
        """Adds a tab to display an image file."""
        scroll_area = QScrollArea()
        image_label = QLabel()
        try:
            pixmap = QPixmap(self.current_file_path)
            image_label.setPixmap(pixmap)
            scroll_area.setWidget(image_label)
        except Exception as e:
            error_label = QLabel(f"Could not load image:\n{e}")
            scroll_area.setWidget(error_label)
        self.tab_widget.addTab(scroll_area, "Image Preview")

    def add_pdf_tab(self):
        """Adds a tab to display extracted text from a PDF."""
        pdf_edit = QTextEdit()
        pdf_edit.setReadOnly(True)
        text = ""
        try:
            with open(self.current_file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text += page.extract_text() + '\n--- End of Page ---\n'
            pdf_edit.setText(text if text else "No text could be extracted from this PDF.")
        except Exception as e:
            pdf_edit.setText(f"Could not extract text from PDF:\n{e}")
        self.tab_widget.addTab(pdf_edit, "PDF Text")

    def add_sqlite_tab(self):
        """Adds a tab to view tables in a SQLite database."""
        db_text_view = QTextEdit()
        db_text_view.setReadOnly(True)
        db_text_view.setFont(QFont("Courier New", 10))
        try:
            con = sqlite3.connect(self.current_file_path)
            cursor = con.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            output = f"Tables in database:\n{', '.join([t[0] for t in tables])}\n\n"
            for table_name in tables:
                output += f"\n--- Table: {table_name[0]} ---\n"
                cursor.execute(f"SELECT * FROM {table_name[0]} LIMIT 20;")
                rows = cursor.fetchall()
                column_names = [description[0] for description in cursor.description]
                output += "\t".join(column_names) + "\n"
                for row in rows:
                    output += "\t".join(map(str, row)) + "\n"
            db_text_view.setText(output)
            con.close()
        except Exception as e:
            db_text_view.setText(f"Could not read SQLite database:\n{e}")
        self.tab_widget.addTab(db_text_view, "SQLite Preview")

    def add_error_tab(self, message):
        """Adds a tab to display an error message."""
        error_edit = QTextEdit()
        error_edit.setReadOnly(True)
        error_edit.setText(message)
        self.tab_widget.addTab(error_edit, "Error")

    def bytes_to_hex_view(self, data, bytes_per_line=16):
        """Converts a byte string into a formatted hex view string."""
        hex_lines = []
        for i in range(0, len(data), bytes_per_line):
            chunk = data[i:i + bytes_per_line]
            
            hex_part = ' '.join(f'{b:02x}' for b in chunk)
            ascii_part = ''.join(chr(b) if 32 <= b <= 126 else '.' for b in chunk)
            
            offset = f'{i:08x}'
            hex_lines.append(f'{offset}  {hex_part:<{bytes_per_line*3}}  |{ascii_part}|')
            
        return '\n'.join(hex_lines)