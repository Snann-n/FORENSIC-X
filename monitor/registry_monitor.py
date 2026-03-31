# monitor/registry_monitor.py
import winreg
import time
from PyQt6.QtCore import QObject, pyqtSignal, QTimer

class RegistryMonitor(QObject):
    change_detected = pyqtSignal(dict)

    def __init__(self, hive, key_to_watch, poll_interval=5):
        super().__init__()
        self.hive = hive
        self.key_to_watch = key_to_watch
        self.poll_interval_ms = poll_interval * 1000
        self._is_running = False
        self.timer = QTimer()
        self.timer.timeout.connect(self.check_for_changes)
        self.snapshot = {}

    def take_snapshot(self):
        """Takes a snapshot of the registry key values."""
        snapshot = {}
        try:
            # The hive is now a parameter
            with winreg.OpenKey(self.hive, self.key_to_watch, 0, winreg.KEY_READ) as key:
                i = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(key, i)
                        snapshot[name] = value
                        i += 1
                    except OSError:
                        break # No more values
        except FileNotFoundError:
            # This is not necessarily an error, the key might just not exist yet
            pass
        except Exception as e:
            self.change_detected.emit({"status": "Error", "key": self.key_to_watch, "value": f"Error taking snapshot: {e}"})
        return snapshot

    def check_for_changes(self):
        """Compares the current state to the snapshot and emits signals for changes."""
        if not self._is_running:
            return

        new_snapshot = self.take_snapshot()
        
        # Check for added or modified values
        for name, value in new_snapshot.items():
            if name not in self.snapshot:
                self.change_detected.emit({
                    "status": "Added", 
                    "hive": self.hive,
                    "key_path": self.key_to_watch, 
                    "value_name": name, 
                    "value_data": str(value)
                })
            elif self.snapshot[name] != value:
                self.change_detected.emit({
                    "status": "Modified", 
                    "hive": self.hive,
                    "key_path": self.key_to_watch, 
                    "value_name": name, 
                    "value_data": str(value)
                })

        # Check for deleted values
        for name in self.snapshot:
            if name not in new_snapshot:
                self.change_detected.emit({
                    "status": "Deleted", 
                    "hive": self.hive,
                    "key_path": self.key_to_watch,
                    "value_name": name,
                    "value_data": ""
                })

        self.snapshot = new_snapshot

    def start(self):
        """Starts the monitoring timer."""
        if self._is_running:
            return
            
        print("Registry monitor starting...")
        self.snapshot = self.take_snapshot() # Get initial state
        self.timer.start(self.poll_interval_ms)
        self._is_running = True
        print(f"Registry monitor started on {self.key_to_watch}")

    def stop(self):
        """Stops the monitoring timer."""
        if not self._is_running:
            return
        
        print("Registry monitor stopping...")
        self.timer.stop()
        self._is_running = False
        print("Registry monitor stopped.")
