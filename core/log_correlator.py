# core/log_correlator.py
import logging
import datetime
import time
from typing import List, Dict, Any, Optional
import re

# Setup logging
logger = logging.getLogger(__name__)

class LogCorrelator:
    """
    Core module for AI-Powered Log Correlation and Anomaly Detection.
    Parses log entries, correlates them based on heuristics, and detects anomalies.
    """

    def __init__(self, logger: Optional[logging.Logger] = None) -> None:
        self.logger = logger if logger else logging.getLogger(self.__class__.__name__)
        self.logger.info("LogCorrelator initialized.")

    def _parse_timestamp(self, log_entry_message: str) -> Optional[int]:
        """
        Attempts to parse a timestamp from a log entry message using common formats.
        Returns Unix timestamp (int) or None if not found/parsed.
        """
        # Common formats: YYYY-MM-DD HH:MM:SS, MM/DD/YYYY HH:MM:SS, ISO 8601
        patterns = [
            r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:\.\d+)?)', # YYYY-MM-DD HH:MM:SS.f
            r'(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2})',         # YYYY/MM/DD HH:MM:SS
            r'(\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2})',         # MM/DD/YYYY HH:MM:SS
            r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2}))' # ISO 8601
        ]
        
        for pattern in patterns:
            match = re.search(pattern, log_entry_message)
            if match:
                try:
                    dt_str = match.group(1)
                    # Handle fractional seconds by truncating for strptime if necessary
                    if '.' in dt_str and len(dt_str.split('.')[-1]) > 6: # More than microsecond precision
                        dt_str = '.'.join(dt_str.split('.')[:-1]) + '.' + dt_str.split('.')[-1][:6]

                    # Try parsing with microsecond precision first
                    try:
                        dt_obj = datetime.datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S.%f")
                    except ValueError:
                        try: # Fallback to second precision
                            dt_obj = datetime.datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
                        except ValueError:
                            try: # Try other common formats
                                dt_obj = datetime.datetime.strptime(dt_str, "%Y/%m/%d %H:%M:%S")
                            except ValueError:
                                try:
                                    dt_obj = datetime.datetime.strptime(dt_str, "%m/%d/%Y %H:%M:%S")
                                except ValueError:
                                    # Handle ISO 8601 with or without Z/timezone
                                    try:
                                        if dt_str.endswith('Z'):
                                            dt_obj = datetime.datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%SZ")
                                            dt_obj = dt_obj.replace(tzinfo=datetime.timezone.utc)
                                        elif '+' in dt_str or '-' in dt_str and 'T' in dt_str.split('T')[1]: # Basic timezone check
                                            dt_obj = datetime.datetime.fromisoformat(dt_str) # Handles ISO 8601 with tz
                                        else:
                                            raise ValueError("No matching format")
                                    except ValueError:
                                        self.logger.debug(f"Could not parse ISO-like timestamp: {dt_str}")
                                        continue # Try next pattern or return None

                    return int(dt_obj.timestamp())
                except Exception as e:
                    self.logger.debug(f"Error parsing timestamp '{match.group(1)}': {e}")
        return None

    def _extract_entities(self, message: str) -> Dict[str, Any]:
        """
        Extracts common entities like IP addresses, usernames, process IDs from a log message.
        """
        entities: Dict[str, Any] = {}
        # IP addresses
        ips = re.findall(r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b', message)
        if ips: entities['ips'] = list(set(ips)) # Use set to avoid duplicates

        # Usernames (simple heuristic: words after 'user' or 'from')
        users = re.findall(r'(?:user|from|by)\s+(\w+)', message, re.IGNORECASE)
        if users: entities['users'] = list(set(users))
        
        # Process IDs (simple heuristic: PID= or [PID:] or process NNNN)
        pids = re.findall(r'(?:PID=|\[PID:|\bprocess\s+)(\d+)\b', message, re.IGNORECASE)
        if pids: entities['pids'] = list(set(pids))

        return entities

    def correlate(self, log_entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Correlates log entries based on timestamps and extracted entities.
        
        Args:
            log_entries: A list of dictionaries, each with at least a 'message' key.
                         Optionally, 'source_file' can indicate the origin.

        Returns:
            A list of correlated events, each enhanced with parsed timestamp and entities.
        """
        self.logger.info(f"Starting correlation for {len(log_entries)} log entries.")
        processed_events: List[Dict[str, Any]] = []

        for i, entry in enumerate(log_entries):
            message = entry.get("message", "")
            source_file = entry.get("source_file", "unknown")
            original_line_num = entry.get("line_number", i)

            timestamp = self._parse_timestamp(message)
            if timestamp is None:
                self.logger.warning(f"Could not parse timestamp for log entry from {source_file}, line {original_line_num}: {message[:100]}...")
                timestamp = int(time.time()) # Use current time as fallback

            entities = self._extract_entities(message)
            
            processed_events.append({
                "ts": timestamp,
                "original_message": message,
                "source_file": source_file,
                "line_number": original_line_num,
                "entities": entities,
                "correlated_id": None # Placeholder for later grouping
            })
        
        # Sort events by timestamp
        processed_events.sort(key=lambda x: x["ts"])

        # Simple correlation heuristic: group events occurring close in time and sharing entities
        correlated_events: List[Dict[str, Any]] = []
        group_id_counter = 0
        
        if not processed_events:
            return []

        current_group: List[Dict[str, Any]] = []
        last_event_ts = processed_events[0]["ts"]

        for event in processed_events:
            # If current event is far from the last event in the group, start a new group
            if current_group and (event["ts"] - last_event_ts > 60): # 60 second window
                group_id_counter += 1
                for gevent in current_group:
                    gevent["correlated_id"] = f"Group_{group_id_counter}"
                    correlated_events.append(gevent)
                current_group = [] # Reset group

            current_group.append(event)
            last_event_ts = event["ts"] # Update last event for next iteration

        # Add the last group
        if current_group:
            group_id_counter += 1
            for gevent in current_group:
                gevent["correlated_id"] = f"Group_{group_id_counter}"
                correlated_events.append(gevent)

        self.logger.info(f"Finished correlation. Found {group_id_counter} potential event groups.")
        return correlated_events

    def detect_anomalies(self, correlated_events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Detects anomalies in a list of correlated events using simple heuristics.
        
        Args:
            correlated_events: A list of correlated event dictionaries.

        Returns:
            A list of dictionaries, each describing a detected anomaly.
        """
        self.logger.info(f"Starting anomaly detection for {len(correlated_events)} correlated events.")
        anomalies: List[Dict[str, Any]] = []

        # Heuristic 1: Multiple failed logins from the same IP in a short time
        failed_logins: Dict[str, List[int]] = {} # IP -> list of timestamps
        for event in correlated_events:
            message = event["original_message"].lower()
            if "failed login" in message or "authentication failure" in message:
                for ip in event["entities"].get("ips", []):
                    failed_logins.setdefault(ip, []).append(event["ts"])
        
        for ip, timestamps in failed_logins.items():
            if len(timestamps) > 3: # More than 3 failed logins
                timestamps.sort()
                # Check if they occurred within a 5-minute window
                if (timestamps[-1] - timestamps[0]) < (5 * 60):
                    anomalies.append({
                        "type": "Brute-force Attempt (Simulated)",
                        "severity": "High",
                        "details": f"Multiple ({len(timestamps)}) failed logins from IP {ip} within a short period.",
                        "events": [e for e in correlated_events if ip in e["entities"].get("ips", []) and "failed login" in e["original_message"].lower()]
                    })
                    self.logger.warning(f"Detected anomaly: Brute-force attempt from {ip}")

        # Heuristic 2: Access to sensitive files followed by outbound network connection
        sensitive_file_access = {} # user/pid -> timestamp of sensitive access
        for event in correlated_events:
            message = event["original_message"].lower()
            if "access sensitive file" in message or "read confidential document" in message:
                identifier = event["entities"].get("users", [None])[0] or event["entities"].get("pids", [None])[0]
                if identifier:
                    sensitive_file_access[identifier] = event["ts"]

        for event in correlated_events:
            message = event["original_message"].lower()
            if ("outbound connection" in message or "upload data" in message) and event["entities"].get("ips"):
                identifier = event["entities"].get("users", [None])[0] or event["entities"].get("pids", [None])[0]
                if identifier and identifier in sensitive_file_access:
                    # If outbound connection happened shortly after sensitive file access
                    if 0 < (event["ts"] - sensitive_file_access[identifier]) < (2 * 60): # within 2 minutes
                        anomalies.append({
                            "type": "Data Exfiltration Suspicion (Simulated)",
                            "severity": "Critical",
                            "details": f"Sensitive file access by {identifier} followed by outbound connection to {event['entities']['ips'][0]} within 2 minutes.",
                            "events": [e for e in correlated_events if identifier in (e["entities"].get("users", []) + e["entities"].get("pids", [])) and ("sensitive file" in e["original_message"].lower() or "outbound connection" in e["original_message"].lower())]
                        })
                        self.logger.warning(f"Detected anomaly: Data exfiltration suspicion involving {identifier}")

        self.logger.info(f"Finished anomaly detection. Found {len(anomalies)} anomalies.")
        return anomalies

# Example usage within a main guard
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    correlator_logger = logging.getLogger("LogCorrelatorTest")
    correlator = LogCorrelator(correlator_logger)

    sample_log_entries = [
        {"message": "2023-10-26 09:59:00 [INFO] User 'guest' logged in from 192.168.1.100.", "source_file": "auth.log"},
        {"message": "2023-10-26 10:00:05 [CRITICAL] Failed login attempt for user 'admin' from 10.0.0.5.", "source_file": "auth.log"},
        {"message": "2023-10-26 10:00:10 [CRITICAL] Failed login attempt for user 'admin' from 10.0.0.5.", "source_file": "auth.log"},
        {"message": "2023-10-26 10:00:15 [CRITICAL] Failed login attempt for user 'admin' from 10.0.0.5.", "source_file": "auth.log"},
        {"message": "2023-10-26 10:00:20 [CRITICAL] Failed login attempt for user 'admin' from 10.0.0.5.", "source_file": "auth.log"},
        {"message": "2023-10-26 10:00:30 [INFO] User 'admin' successfully logged in from 192.168.1.50.", "source_file": "auth.log"},
        {"message": "2023-10-26 10:01:00 [ALERT] Access sensitive file '/var/log/secrets.txt' by user 'admin' (PID=1234).", "source_file": "sys.log"},
        {"message": "2023-10-26 10:01:15 [NOTICE] Outbound connection to 203.0.113.10:443 initiated by process 1234.", "source_file": "net.log"},
        {"message": "2023-10-26 10:05:00 [INFO] Regular system backup initiated.", "source_file": "sys.log"},
        {"message": "2023-10-26 11:00:00 [INFO] User 'admin' logged out.", "source_file": "auth.log"},
    ]

    print("\n--- Correlating Logs ---")
    correlated = correlator.correlate(sample_log_entries)
    for event in correlated:
        print(f"TS: {datetime.datetime.fromtimestamp(event['ts'])}, Group: {event['correlated_id']}, Msg: {event['original_message'][:70]}...")

    print("\n--- Detecting Anomalies ---")
    anomalies = correlator.detect_anomalies(correlated)
    if anomalies:
        for anomaly in anomalies:
            print(f"\nANOMALY ({anomaly['severity']}): {anomaly['type']}")
            print(f"Details: {anomaly['details']}")
            print("Involved Events:")
            for event in anomaly['events']:
                print(f"  - {datetime.datetime.fromtimestamp(event['ts'])}: {event['original_message']}")
    else:
        print("No anomalies detected.")
