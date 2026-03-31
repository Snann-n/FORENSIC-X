# monitor/filesystem_monitor.py
import time
from PyQt6.QtCore import QObject, pyqtSignal
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class FileSystemMonitorHandler(FileSystemEventHandler):
    def __init__(self, signal_emitter):
        super().__init__()
        self.signal_emitter = signal_emitter

    def on_created(self, event):
        """
        Called when a file or directory is created.
        """
        if not event.is_directory:
            self.signal_emitter.emit({'event_type': event.event_type, 'src_path': event.src_path})

class FileSystemMonitor(QObject):
    # Emits a dictionary for a structured event
    change_detected = pyqtSignal(dict)

    def __init__(self, path_to_watch):
        super().__init__()
        self.path_to_watch = path_to_watch
        self.observer = Observer()
        self.event_handler = FileSystemMonitorHandler(self.change_detected)
        self._is_running = False

    def start(self):
        """Starts the monitoring in a non-blocking way."""
        if self._is_running:
            return
        
        self.observer.schedule(self.event_handler, self.path_to_watch, recursive=True)
        self.observer.start()
        self._is_running = True
        print(f"File System Monitor started on: {self.path_to_watch}")

    def stop(self):
        """Stops the monitoring."""
        if not self._is_running:
            return
            
        self.observer.stop()
        self.observer.join()
        self._is_running = False
        print("File System Monitor stopped.")
