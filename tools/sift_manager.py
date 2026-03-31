# tools/sift_manager.py
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit, QLabel
from core.sift_connector import sift_connector
from ui.workers import SIFTWorker # Import the SIFTWorker

class SIFTManagerWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SIFT Connection Manager")
        self.setGeometry(300, 300, 400, 200)
        self.worker = None # To hold a reference to the running worker

        layout = QVBoxLayout()
        
        # Hostname
        h_layout = QHBoxLayout()
        h_layout.addWidget(QLabel("Hostname/IP:"))
        self.hostname_input = QLineEdit()
        h_layout.addWidget(self.hostname_input)
        layout.addLayout(h_layout)

        # Username
        u_layout = QHBoxLayout()
        u_layout.addWidget(QLabel("Username:"))
        self.username_input = QLineEdit()
        u_layout.addWidget(self.username_input)
        layout.addLayout(u_layout)

        # Password
        p_layout = QHBoxLayout()
        p_layout.addWidget(QLabel("Password:"))
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        p_layout.addWidget(self.password_input)
        layout.addLayout(p_layout)

        # Buttons
        button_layout = QHBoxLayout()
        self.connect_button = QPushButton("Connect")
        self.connect_button.clicked.connect(self.connect)
        button_layout.addWidget(self.connect_button)

        self.disconnect_button = QPushButton("Disconnect")
        self.disconnect_button.clicked.connect(self.disconnect)
        button_layout.addWidget(self.disconnect_button)
        layout.addLayout(button_layout)
        
        self.status_label = QLabel("Not connected.")
        layout.addWidget(self.status_label)

        self.setLayout(layout)
        
    def _set_ui_enabled(self, enabled: bool):
        """Disables or enables UI components during processing."""
        self.hostname_input.setEnabled(enabled)
        self.username_input.setEnabled(enabled)
        self.password_input.setEnabled(enabled)
        self.connect_button.setEnabled(enabled)
        self.disconnect_button.setEnabled(enabled)

    def connect(self):
        hostname = self.hostname_input.text()
        username = self.username_input.text()
        password = self.password_input.text()
        
        if not all([hostname, username, password]):
            self.status_label.setText("Please fill in all fields.")
            return
        
        self._set_ui_enabled(False)
        self.status_label.setText("Connecting...")
        
        # Use SIFTWorker to run the connect method in a separate thread
        self.worker = SIFTWorker(sift_connector.connect, kwargs={"hostname": hostname, "username": username, "password": password})
        self.worker.result_ready.connect(self._handle_result)
        self.worker.error_ready.connect(self._handle_result) # Can use the same handler for simplicity
        self.worker.finished.connect(lambda: self._set_ui_enabled(True))
        self.worker.start()

    def disconnect(self):
        self._set_ui_enabled(False)
        self.status_label.setText("Disconnecting...")
        
        # Use SIFTWorker to run the disconnect method
        self.worker = SIFTWorker(sift_connector.disconnect, kwargs={})
        self.worker.result_ready.connect(self._handle_result)
        self.worker.error_ready.connect(self._handle_result)
        self.worker.finished.connect(lambda: self._set_ui_enabled(True))
        self.worker.start()

    def _handle_result(self, result: str):
        """Handles the result from the SIFTWorker."""
        self.status_label.setText(result)

TOOL_NAME = "SIFT Connection Manager"
def run(**kwargs):
    # This is a bit of a hack, as our current tool runner expects a string return
    # In a real scenario, we'd want a better way to handle UI tools
    sift_manager_window = SIFTManagerWindow()
    sift_manager_window.show()
    return "SIFT Connection Manager window opened."
