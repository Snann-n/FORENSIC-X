# ui/command_center_window.py
"""
Provides a Command Center Dashboard, a SOC-style interface for real-time
system monitoring, threat alerts, and quick tool access.
"""
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QGridLayout, QTextEdit
)
from PyQt6.QtCore import Qt, QTimer
# TODO: Import psutil for live stats and link to monitor/ module
# import psutil

class CommandCenterWindow(QMainWindow):
    """
    A real-time dashboard for monitoring system activity and threats.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("FORENSIC X - Command Center")
        self.setGeometry(100, 100, 1600, 900)
        self.setObjectName("CommandCenterWindow")

        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)
        
        self.build_ui()

        # Timer for updating live data
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.update_metrics)
        self.update_timer.start(2000) # Update every 2 seconds

    def build_ui(self):
        """Constructs the UI layout."""
        main_layout = QGridLayout(self.main_widget)

        # --- Left Panel: Live System Stats ---
        stats_panel = self.create_stat_panel()
        main_layout.addWidget(stats_panel, 0, 0, 2, 1)

        # --- Center Panel: Monitors & Alerts ---
        monitor_panel = self.create_monitor_panel()
        main_layout.addWidget(monitor_panel, 0, 1, 1, 1)

        # --- Bottom Center: Quick Launch ---
        quick_launch_panel = self.create_quick_launch_panel()
        main_layout.addWidget(quick_launch_panel, 1, 1, 1, 1)

        # --- Right Panel: AI Suggestions ---
        ai_panel = self.create_ai_panel()
        main_layout.addWidget(ai_panel, 0, 2, 2, 1)
        
        main_layout.setColumnStretch(0, 1)
        main_layout.setColumnStretch(1, 2)
        main_layout.setColumnStretch(2, 1)

    def create_stat_panel(self):
        """Creates the panel for live CPU, RAM, and Network graphs."""
        panel = QFrame()
        panel.setObjectName("dashboardPanel")
        layout = QVBoxLayout(panel)
        
        layout.addWidget(QLabel("SYSTEM STATUS"))
        
        # TODO: Replace these with actual graph widgets (e.g., PyQTGraph)
        self.cpu_label = QLabel("CPU Usage: --%")
        self.ram_label = QLabel("RAM Usage: --%")
        self.net_label = QLabel("Network I/O: -- MB/s")
        self.threat_label = QLabel("Threat Level: MINIMAL")
        self.threat_label.setObjectName("threatLabel")
        
        layout.addWidget(self.cpu_label)
        layout.addWidget(self.create_placeholder_graph())
        layout.addWidget(self.ram_label)
        layout.addWidget(self.create_placeholder_graph())
        layout.addWidget(self.net_label)
        layout.addWidget(self.create_placeholder_graph())
        layout.addStretch()
        layout.addWidget(self.threat_label)
        return panel

    def create_monitor_panel(self):
        """Creates the panel for real-time alerts and running processes."""
        panel = QFrame()
        panel.setObjectName("dashboardPanel")
        layout = QVBoxLayout(panel)
        
        layout.addWidget(QLabel("REAL-TIME MONITORS"))
        
        # TODO: Link to monitor.filesystem_monitor and registry_monitor
        self.alert_feed = QTextEdit()
        self.alert_feed.setReadOnly(True)
        self.alert_feed.setPlaceholderText("USB insertions, file changes, and registry modifications will appear here...")
        layout.addWidget(self.alert_feed)
        
        # TODO: Link to a process monitor
        self.process_feed = QTextEdit()
        self.process_feed.setReadOnly(True)
        self.process_feed.setPlaceholderText("Key running processes...")
        layout.addWidget(self.process_feed)
        
        return panel

    def create_quick_launch_panel(self):
        """Creates the panel with quick launch buttons for major tools."""
        panel = QFrame()
        panel.setObjectName("dashboardPanel")
        layout = QVBoxLayout(panel)
        layout.addWidget(QLabel("QUICK LAUNCH"))
        
        button_grid = QGridLayout()
        # TODO: Connect these buttons to the main_window's tool launcher logic
        button_grid.addWidget(QPushButton("Volatility"), 0, 0)
        button_grid.addWidget(QPushButton("Yara Scan"), 0, 1)
        button_grid.addWidget(QPushButton("Cuckoo Sandbox"), 1, 0)
        button_grid.addWidget(QPushButton("Mobile Forensics"), 1, 1)
        button_grid.addWidget(QPushButton("SIFT Tools"), 2, 0)
        
        layout.addLayout(button_grid)
        return panel

    def create_ai_panel(self):
        """Creates the panel for AI suggestions."""
        panel = QFrame()
        panel.setObjectName("dashboardPanel")
        layout = QVBoxLayout(panel)
        layout.addWidget(QLabel("AI SUGGESTIONS"))
        
        # TODO: Link to AI agent to generate contextual suggestions
        self.ai_suggestions = QTextEdit()
        self.ai_suggestions.setReadOnly(True)
        self.ai_suggestions.setText(
            "• High CPU usage detected. Consider running Process Explorer.\n\n"
            "• New USB device inserted. Recommend running USB History tool.\n\n"
            "• Suspicious network traffic pattern observed. Suggest starting Packet Sniffer."
        )
        layout.addWidget(self.ai_suggestions)
        return panel

    def create_placeholder_graph(self):
        """Returns a placeholder widget for a graph."""
        graph_placeholder = QLabel("[ Placeholder for Live Graph ]")
        graph_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        graph_placeholder.setFrameShape(QFrame.Shape.Box)
        graph_placeholder.setMinimumHeight(80)
        return graph_placeholder

    def update_metrics(self):
        """Updates the live metric labels. Placeholder logic."""
        # TODO: Replace with real data from psutil
        import random
        self.cpu_label.setText(f"CPU Usage: {random.randint(5, 40)}%")
        self.ram_label.setText(f"RAM Usage: {random.randint(50, 80)}%")
        self.net_label.setText(f"Network I/O: {random.uniform(0.1, 5.5):.2f} MB/s")
        
        # Dummy alert logic
        if random.randint(0, 20) == 5:
            self.alert_feed.append("ALERT: New USB device detected (Kingston DataTraveler).")
        if random.randint(0, 30) == 10:
             self.threat_label.setText("Threat Level: ELEVATED")
             self.threat_label.setStyleSheet("color: #ff5555;")

    def closeEvent(self, event):
        """Stops the timer when the window is closed."""
        self.update_timer.stop()
        super().closeEvent(event)
