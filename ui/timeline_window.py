# ui/timeline_window.py
"""
The Global Forensic Timeline Visualizer provides a comprehensive, interactive
display of all time-based events collected during an investigation.
"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QGraphicsView, QGraphicsScene, QTreeWidget, QTreeWidgetItem,
    QSplitter, QFileDialog
)
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QColor, QPen, QBrush

from core.data_bus import data_bus
import datetime
import json

class TimelineWindow(QMainWindow):
    """
    A window for visualizing forensic events over time, with grouping,
    zooming, and detailed event inspection capabilities.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("FORENSIC X - Global Timeline Visualizer")
        self.setGeometry(150, 150, 1400, 800)
        self.setObjectName("TimelineWindow")

        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)
        self.events = [] # To store the raw event data
        self.build_ui()
        self.refresh_data() # Load initial data from data bus

    def build_ui(self):
        """Constructs the main UI layout."""
        main_layout = QVBoxLayout(self.main_widget)
        
        # --- Toolbar ---
        toolbar = QFrame()
        toolbar.setObjectName("timelineToolbar")
        toolbar_layout = QHBoxLayout(toolbar)
        
        btn_refresh = QPushButton("Refresh Data")
        btn_refresh.clicked.connect(self.refresh_data)
        toolbar_layout.addWidget(btn_refresh)
        
        toolbar_layout.addStretch(1)

        btn_export_csv = QPushButton("Export as CSV")
        btn_export_csv.clicked.connect(self.export_csv)
        toolbar_layout.addWidget(btn_export_csv)
        
        btn_export_json = QPushButton("Export as JSON")
        btn_export_json.clicked.connect(self.export_json)
        toolbar_layout.addWidget(btn_export_json)
        
        main_layout.addWidget(toolbar)

        # --- Main Splitter ---
        splitter = QSplitter(Qt.Orientation.Vertical)
        main_layout.addWidget(splitter)

        # --- Top: Timeline Graphic ---
        self.timeline_view = QGraphicsView()
        self.timeline_scene = QGraphicsScene()
        self.timeline_view.setScene(self.timeline_scene)
        self.timeline_view.setObjectName("timelineView")
        splitter.addWidget(self.timeline_view)

        # --- Bottom: Event Tree ---
        self.event_tree = QTreeWidget()
        self.event_tree.setObjectName("eventTree")
        self.event_tree.setColumnCount(4)
        self.event_tree.setHeaderLabels(["Timestamp", "Source", "Type", "Details"])
        self.event_tree.itemClicked.connect(self.on_event_selected)
        splitter.addWidget(self.event_tree)
        
        splitter.setSizes([300, 500])

    def refresh_data(self):
        """Fetches the latest timeline data from the data bus and reloads the view."""
        self.events = data_bus.get_evidence("timeline")
        print(f"[Timeline] Refreshed data. Found {len(self.events)} events in the data bus.")
        self.load_events(self.events)

    def load_events(self, events):
        """
        Loads event data into the tree and visualizer.
        
        Args:
            events (list): A list of event dictionaries.
        """
        self.event_tree.clear()
        self.timeline_scene.clear()

        if not events:
            return

        # Group events by source for the tree view
        grouped_events = {}
        for event in events:
            source = event.get("source", "Unknown")
            if source not in grouped_events:
                grouped_events[source] = []
            grouped_events[source].append(event)

        for source, event_list in grouped_events.items():
            parent_item = QTreeWidgetItem(self.event_tree, [source])
            # Sort events by timestamp before displaying
            sorted_event_list = sorted(event_list, key=lambda x: self._normalize_timestamp(x.get('ts', 0)))
            for event in sorted_event_list:
                ts = self._normalize_timestamp(event.get("ts", 0))
                # Format timestamp for display
                dt_object = datetime.datetime.fromtimestamp(ts)
                timestamp_str = dt_object.strftime('%Y-%m-%d %H:%M:%S.%f')

                child_item = QTreeWidgetItem(parent_item, [
                    timestamp_str,
                    event.get("source", ""),
                    event.get("evt_type", ""),
                    event.get("details", "")
                ])
                # Store the full event data in the item
                child_item.setData(0, Qt.ItemDataRole.UserRole, event)
            parent_item.setExpanded(True)

        self.draw_timeline(events)
        for col in range(self.event_tree.columnCount()):
            self.event_tree.resizeColumnToContents(col)

    def draw_timeline(self, events):
        """
        Draws a simplified representation of events on the timeline.
        
        Args:
            events (list): A list of event dictionaries.
        """
        self.timeline_scene.setSceneRect(0, 0, 1200, 100)
        pen = QPen(QColor("#4ea8de"))
        
        self.timeline_scene.addLine(50, 50, 1150, 50, pen)

        if not events:
            return

        sorted_events = sorted(events, key=lambda x: self._normalize_timestamp(x.get('ts', 0)))
        
        color_map = {
            "cuckoo_sandbox": QColor("#ff6b6b"), # Red for dynamic analysis
            "remnux_yara": QColor("#ffb86b"),    # Orange for YARA
            "remnux_static": QColor("#f9ff6b"),   # Yellow for static
            "plaso": QColor("#6bffb8"),          # Green for timeline
            "volatility": QColor("#6bb8ff"),     # Blue for memory
            "sleuthkit": QColor("#b86bff"),      # Purple for disk
        }

        first_ts = self._normalize_timestamp(sorted_events[0].get('ts'))
        last_ts = self._normalize_timestamp(sorted_events[-1].get('ts'))
        time_range = last_ts - first_ts
        if time_range == 0: time_range = 1

        for i, event in enumerate(sorted_events):
            ts = self._normalize_timestamp(event.get('ts'))
            
            # Calculate position based on time
            time_ratio = (ts - first_ts) / time_range
            x = 50 + (1100 * time_ratio)
            
            source = event.get("source", "Unknown").lower()
            color = QColor("#dddddd") # Default color
            for key, c in color_map.items():
                if key in source:
                    color = c
                    break

            brush = QBrush(color)
            
            y = 30 if i % 2 == 0 else 50
            
            dot = self.timeline_scene.addEllipse(x-4, y, 8, 8, pen, brush)
            dt_object = datetime.datetime.fromtimestamp(ts)
            tooltip_ts = dt_object.strftime('%Y-%m-%d %H:%M:%S')
            dot.setToolTip(f"{tooltip_ts}\n{event.get('details', '')}")
            
            line = self.timeline_scene.addLine(x, 50, x, y+4, pen)

    def on_event_selected(self, item, column):
        """
        Handles selection of an event in the tree view.
        """
        event_data = item.data(0, Qt.ItemDataRole.UserRole)
        if event_data:
            # For now, just print. A detail panel would be better.
            print(f"Selected event: {json.dumps(event_data, indent=2)}")

    def export_csv(self):
        """Exports the timeline data to a CSV file."""
        if not self.events:
            print("No events to export.")
            return
            
        path, _ = QFileDialog.getSaveFileName(self, "Save CSV", "", "CSV Files (*.csv)")
        if not path: return

        import csv
        try:
            with open(path, 'w', newline='', encoding='utf-8') as f:
                # Use a flexible set of headers based on all available keys
                headers = sorted(list(set(key for event in self.events for key in event.keys())))
                writer = csv.DictWriter(f, fieldnames=headers)
                writer.writeheader()
                writer.writerows(self.events)
            print(f"Successfully exported {len(self.events)} events to {path}")
        except Exception as e:
            print(f"Error exporting to CSV: {e}")

    def export_json(self):
        """Exports the timeline data to a JSON file."""
        if not self.events:
            print("No events to export.")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Save JSON", "", "JSON Files (*.json)")
        if not path: return
        
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(self.events, f, indent=4)
            print(f"Successfully exported {len(self.events)} events to {path}")
        except Exception as e:
            print(f"Error exporting to JSON: {e}")

    def _normalize_timestamp(self, ts_val: any) -> int:
        """
        Normalizes various timestamp values to Unix epoch (integer seconds).
        Handles milliseconds and various string formats.
        """
        if isinstance(ts_val, (int, float)):
            if ts_val > 1000000000000: return int(ts_val // 1000)
            return int(ts_val)
        elif isinstance(ts_val, str):
            try:
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S.%f"):
                    try: return int(datetime.datetime.strptime(ts_val, fmt).timestamp())
                    except ValueError: continue
                return int(time.time())
            except Exception: return int(time.time())
        return int(time.time())