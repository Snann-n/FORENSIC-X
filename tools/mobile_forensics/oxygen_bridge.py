import os
import logging
import sqlite3
import datetime
import time
from typing import Optional, List, Dict, Any, Tuple
import shutil # Added for main guard example
import json # Added to return JSON output in run()
import tempfile

# Setup logging
logger = logging.getLogger(__name__)

TOOL_NAME = "Oxygen Bridge"

def run(args: dict) -> str:
    """
    Integrates the OxygenBridge to analyze data related to Oxygen Forensics.

    Args:
        args (dict): A dictionary containing 'path'.

    Returns:
        str: A summary of the analyzed data, or an error message.
    """
    disclaimer = "[SIMULATION] This tool simulates parsing an Oxygen Forensics export. It uses simple heuristics to find and parse common database files.\n"
    path = args.get("path")

    if not path:
        return "[TOOL ERROR] Oxygen Bridge - Missing 'path' argument."

    try:
        bridge = OxygenBridge(path, logger=logger)
        evidence = bridge.analyze()
        # Return the full evidence data as JSON for now. A more advanced UI would display this
        return disclaimer + json.dumps(evidence, indent=2)

    except FileNotFoundError as e:
        return f"[TOOL ERROR] Oxygen Bridge - File not found: {e}"
    except ValueError as e:
        return f"[TOOL ERROR] Oxygen Bridge - Invalid input: {e}"
    except Exception as e:
        logger.exception("Error running Oxygen Bridge:")
        return f"[TOOL ERROR] Oxygen Bridge - An unexpected error occurred: {e}"

# Define the shared evidence model structure for clarity
SHARED_EVIDENCE_MODEL = {
    "source": str,
    "device": {
        "make": Optional[str],
        "model": Optional[str],
        "identifier": Optional[str]
    },
    "artifacts": [],  # list of artifact dicts, each with "type","data","path"
    "timeline": [],  # normalized timeline events: {"ts": unix_ts, "evt_type":..., "details":...}
    "summary": str
}

class OxygenBridge:
    """
    Simulates bridging to Oxygen Forensics data by identifying and parsing
    SQLite database files from common messaging applications.
    """

    def __init__(self, path: str, logger: Optional[logging.Logger] = None) -> None:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Oxygen data path not found: {path}")
        self.path = path
        self.logger = logger if logger else logging.getLogger(self.__class__.__name__)
        self.logger.info(f"OxygenBridge initialized for path: {path}")

    def analyze(self) -> Dict[str, Any]:
        """
        Analyzes the provided path for SQLite database files and extracts relevant data.
        Returns the shared evidence model.
        """
        evidence_data = SHARED_EVIDENCE_MODEL.copy()
        evidence_data["source"] = f"oxygen:{self.path}"
        evidence_data["device"] = {"make": "Generic", "model": "Mobile Device", "identifier": "Oxygen-Export"}
        evidence_data["artifacts"] = []
        evidence_data["timeline"] = []
        evidence_data["summary"] = "No data found by Oxygen Bridge."

        try:
            db_files = self._find_sqlite_db_files(self.path)
            self.logger.info(f"Found {len(db_files)} potential SQLite DBs.")

            all_messages = []
            all_media = []

            for db_path, app_type in db_files:
                self.logger.info(f"Extracting data from {app_type} DB: {db_path}")
                extracted_data = self._extract_sqlite(db_path, app_type)
                
                if extracted_data.get("messages"):
                    all_messages.extend(extracted_data["messages"])
                    evidence_data["artifacts"].append({"type": f"{app_type}_messages", "data": extracted_data["messages"], "path": db_path})
                if extracted_data.get("media"):
                    all_media.extend(extracted_data["media"])
                    evidence_data["artifacts"].append({"type": f"{app_type}_media", "data": extracted_data["media"], "path": db_path})
                
                # Simulate WAL parsing (simple heuristic)
                wal_path = db_path + "-wal"
                if os.path.exists(wal_path):
                    self.logger.info(f"Parsing WAL file for {db_path} (simulated): {wal_path}")
                    wal_events = self._parse_wal(wal_path)
                    evidence_data["timeline"].extend(wal_events)
                    evidence_data["artifacts"].append({"type": f"{app_type}_wal_data", "data": wal_events, "path": wal_path})

            # Build timeline from messages
            for msg in all_messages:
                ts = self._normalize_timestamp(msg.get("timestamp", int(time.time())))
                evidence_data["timeline"].append({
                    "ts": ts,
                    "evt_type": f"{msg.get('app_type', 'unknown')}_message",
                    "details": f"From: {msg.get('sender', 'N/A')}, Content: {msg.get('content', '')[:50]}"
                })
            
            # Add media to timeline
            for media in all_media:
                ts = self._normalize_timestamp(media.get("timestamp", int(time.time())))
                evidence_data["timeline"].append({
                    "ts": ts,
                    "evt_type": f"{media.get('app_type', 'unknown')}_media",
                    "details": f"Media: {media.get('filename', 'N/A')} ({media.get('type', 'N/A')})"
                })

            evidence_data["timeline"] = sorted(evidence_data["timeline"], key=lambda x: x["ts"])
            evidence_data["summary"] = self._generate_summary(evidence_data["artifacts"])

        except Exception as e:
            self.logger.error(f"Error analyzing Oxygen data {self.path}: {e}")
            evidence_data["summary"] = f"Error analyzing Oxygen data: {e}"

        return evidence_data

    def _find_sqlite_db_files(self, scan_path: str) -> List[Tuple[str, str]]:
        """
        Identifies SQLite DB files for WhatsApp, Telegram, Signal by filename patterns.
        Returns a list of (db_path, app_type).
        """
        db_files: List[Tuple[str, str]] = []
        for root, _, files in os.walk(scan_path):
            for file in files:
                lower_file = file.lower()
                full_path = os.path.join(root, file)
                if lower_file.endswith('.db'):
                    if "msgstore" in lower_file or "wa.db" in lower_file:
                        db_files.append((full_path, "whatsapp"))
                    elif "telegram" in lower_file: # Simplified, Telegram DBs are more complex
                        db_files.append((full_path, "telegram"))
                    elif "signal" in lower_file: # Simplified
                        db_files.append((full_path, "signal"))
                    # Add more patterns for other apps as needed
        return db_files

    def _extract_sqlite(self, db_path: str, app_type: str) -> Dict[str, List[Dict[str, Any]]]:
        """
        Reads messages and media metadata from a SQLite database using sqlite3.
        Implements safe queries.
        """
        extracted_data: Dict[str, List[Dict[str, Any]]] = {"messages": [], "media": []}
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()

            if app_type == "whatsapp":
                # Simulate WhatsApp msgstore.db parsing
                # Query for messages
                cursor.execute("SELECT _id, key_remote_jid, data, timestamp FROM message ORDER BY timestamp ASC LIMIT 100")
                for row in cursor.fetchall():
                    extracted_data["messages"].append({
                        "app_type": app_type,
                        "id": row[0],
                        "sender": row[1],
                        "content": row[2],
                        "timestamp": row[3] // 1000 # Convert ms to s for Unix epoch
                    })
                # Simulate media messages (placeholder)
                cursor.execute("SELECT _id, media_name, file_path, timestamp FROM message_media ORDER BY timestamp ASC LIMIT 50")
                for row in cursor.fetchall():
                    extracted_data["media"].append({
                        "app_type": app_type,
                        "id": row[0],
                        "filename": row[1],
                        "path": row[2],
                        "type": "attachment",
                        "timestamp": row[3] // 1000
                    })
            elif app_type == "telegram":
                # TODO: Implement more specific Telegram DB parsing
                # For now, simulate generic message extraction
                cursor.execute("SELECT id, text, date FROM messages ORDER BY date ASC LIMIT 100")
                for row in cursor.fetchall():
                    extracted_data["messages"].append({
                        "app_type": app_type,
                        "id": row[0],
                        "sender": "N/A", # More complex in Telegram
                        "content": row[1],
                        "timestamp": row[2] # Already Unix epoch
                    })
            # Add more app_type specific parsing here

        except sqlite3.Error as e:
            self.logger.error(f"SQLite error in {db_path}: {e}")
        except Exception as e:
            self.logger.error(f"Error extracting SQLite data from {db_path}: {e}")
        finally:
            if conn:
                conn.close()
        return extracted_data

    def _parse_wal(self, wal_path: str) -> List[Dict[str, Any]]:
        """
        Parses a WAL (Write-Ahead Log) file using simple heuristics.
        This is a highly simplified stub, as WAL parsing is complex and binary-level.
        TODO: A proper WAL parser would involve understanding SQLite's internal WAL format.
        """
        self.logger.warning(f"Simulating WAL file parsing for: {wal_path}")
        wal_events: List[Dict[str, Any]] = []
        try:
            with open(wal_path, 'rb') as f:
                # Read a few bytes and make a guess
                header = f.read(32) # WAL header is 32 bytes
                if len(header) == 32:
                    # Very basic heuristic: if it looks like a WAL header, log an event
                    # This is NOT a real parser.
                    if header[0:4] == b'\x30\x30\x30\x30' and header[4:8] == b'\x00\x00\x00\x01': # SQLite WAL magic
                        self.logger.info("Detected SQLite WAL magic header (simulated).")
                        wal_events.append({
                            "ts": int(time.time()),
                            "evt_type": "wal_activity",
                            "details": f"Simulated WAL activity detected in {os.path.basename(wal_path)}"
                        })
        except Exception as e:
            self.logger.error(f"Error simulating WAL parsing for {wal_path}: {e}")
        return wal_events

    def _generate_summary(self, artifacts: List[Dict[str, Any]]) -> str:
        """Generates a short summary from the parsed artifacts."""
        summary_parts = []
        for artifact in artifacts:
            if "messages" in artifact["type"]:
                summary_parts.append(f"{len(artifact['data'])} {artifact['type'].replace('_messages', '')} messages")
            elif "media" in artifact["type"]:
                summary_parts.append(f"{len(artifact['data'])} {artifact['type'].replace('_media', '')} media files")
            elif "wal_data" in artifact["type"]:
                summary_parts.append(f"{len(artifact['data'])} WAL entries")
        
        if summary_parts:
            return f"Oxygen analysis found: {', '.join(summary_parts)}."
        return "Oxygen analysis found no recognized mobile artifacts."

    def _normalize_timestamp(self, ts_val: Any) -> int:
        """
        Normalizes various timestamp values to Unix epoch (integer seconds).
        Handles milliseconds (common in some mobile DBs).
        """
        if isinstance(ts_val, (int, float)):
            # Assume it's already Unix epoch, convert ms to s if very large
            if ts_val > 1000000000000: # Heuristic for milliseconds
                return int(ts_val // 1000)
            return int(ts_val)
        elif isinstance(ts_val, str):
            try:
                # Attempt to parse common datetime strings
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S.%f"):
                    try:
                        dt_obj = datetime.datetime.strptime(ts_val, fmt)
                        return int(dt_obj.timestamp())
                    except ValueError:
                        continue
                self.logger.warning(f"Could not parse string timestamp '{ts_val}'. Using current time.")
                return int(time.time())
            except Exception:
                self.logger.warning(f"Error parsing string timestamp '{ts_val}'. Using current time.")
                return int(time.time())
        else:
            self.logger.warning(f"Unsupported timestamp type '{type(ts_val)}'. Using current time.")
            return int(time.time())


# Example usage within a main guard
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_logger = logging.getLogger("OxygenBridgeTest")

    # Create dummy DB files and a WAL file
    dummy_data_path = tempfile.mkdtemp(prefix="oxygen_test_data_")
    whatsapp_db_path = os.path.join(dummy_data_path, "msgstore.db")
    telegram_db_path = os.path.join(dummy_data_path, "telegram.db")
    whatsapp_wal_path = os.path.join(dummy_data_path, "msgstore.db-wal")

    # Create dummy SQLite DBs
    conn_wa = sqlite3.connect(whatsapp_db_path)
    cursor_wa = conn_wa.cursor()
    cursor_wa.execute("CREATE TABLE message (_id INTEGER PRIMARY KEY, key_remote_jid TEXT, data TEXT, timestamp INTEGER)")
    cursor_wa.execute("INSERT INTO message VALUES (1, '12345', 'Hello from WA', 1678886400000)")
    cursor_wa.execute("INSERT INTO message VALUES (2, '54321', 'Reply from WA', 1678886500000)")
    cursor_wa.execute("CREATE TABLE message_media (_id INTEGER PRIMARY KEY, media_name TEXT, file_path TEXT, timestamp INTEGER)")
    cursor_wa.execute("INSERT INTO message_media VALUES (1, 'photo.jpg', '/media/photo.jpg', 1678886450000)")
    conn_wa.commit()
    conn_wa.close()

    conn_tg = sqlite3.connect(telegram_db_path)
    cursor_tg = conn_tg.cursor()
    cursor_tg.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, text TEXT, date INTEGER)")
    cursor_tg.execute("INSERT INTO messages VALUES (101, 'Hi Telegram', 1678887000)")
    conn_tg.commit()
    conn_tg.close()

    # Create a dummy WAL file
    with open(whatsapp_wal_path, 'wb') as f:
        f.write(b'\x30\x30\x30\x30\x00\x00\x00\x01' + b'\x00'*24) # Simulate WAL header

    try:
        oxygen_analyzer = OxygenBridge(dummy_data_path, logger=test_logger)
        evidence = oxygen_analyzer.analyze()
        print(f"\nOxygen Analysis Result: {evidence['summary']}")
        # import json
        # print(json.dumps(evidence, indent=2))
    except Exception as e:
        print(f"Oxygen Test Error: {e}")
    finally:
        shutil.rmtree(dummy_data_path)