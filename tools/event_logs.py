# tools/event_logs.py
import logging
import subprocess
import re
from core.data_bus import data_bus
from core.utils import is_admin

TOOL_NAME = "Event Logs"

def parse_event_log(log_text):
    """
    Parses a single event log entry from text format into a dictionary.
    """
    event = {}
    current_key = None
    buffer = ""

    for line in log_text.split('\n'):
        match = re.match(r'([^:]+?):\s+(.*)', line)
        if match:
            # If we have a current key, save the buffered value
            if current_key:
                event[current_key] = buffer.strip()
            
            current_key = match.group(1).strip()
            buffer = match.group(2).strip()
        else:
            # This line is a continuation of the previous key's value
            buffer += " " + line.strip()

    # Add the last buffered value
    if current_key:
        event[current_key] = buffer.strip()
        
    return event

def run(**args):
    """
    Queries the Windows Event Logs using wevtutil, parses them, and publishes
    them to the data bus.
    """
    if not is_admin():
        return "[TOOL ERROR] Administrator privileges are required to access Security Event Logs."

    logging.debug("Starting Event Logs tool.")
    try:
        # Get the last 10 security events in reverse order
        command = ["wevtutil", "qe", "Security", "/c:10", "/rd:true", "/f:text"]
        logging.debug(f"Executing command: {' '.join(command)}")
        result = subprocess.run(command, capture_output=True, text=True, check=True, encoding='utf-8', timeout=30)
        logging.debug("Command executed successfully.")
        
        raw_logs = result.stdout
        logging.debug(f"Raw wevtutil output (first 500 chars): {raw_logs[:500]}")
        
        # Events are separated by double newlines
        log_entries_text = raw_logs.strip().split('\n\n')
        logging.debug(f"Split into {len(log_entries_text)} raw log entries.")
        
        parsed_events = []
        for i, entry_text in enumerate(log_entries_text):
            if entry_text.strip():
                # The text from wevtutil includes a header like "Event[X]:". We remove it.
                if entry_text.startswith("Event["):
                    entry_text = entry_text.split('\n', 1)[-1]
                
                event = parse_event_log(entry_text)
                if event:
                    parsed_events.append(event)
        logging.debug(f"Parsed {len(parsed_events)} events.")

        # Publish to data bus
        if parsed_events:
            data_bus.add_evidence(TOOL_NAME, "event_logs", parsed_events)
            logging.debug("Events published to data bus.")
            
        return raw_logs # Return the raw logs for direct display
        
    except FileNotFoundError:
        return "[TOOL ERROR] wevtutil not found. This tool is only for Windows."
    except subprocess.TimeoutExpired:
        return "[TOOL ERROR] wevtutil command timed out after 30 seconds."
    except subprocess.CalledProcessError as e:
        return f"[TOOL ERROR] An error occurred while running wevtutil: {e}\n{e.stderr}"
    except Exception as e:
        return f"[TOOL ERROR] An unexpected error occurred: {e}"
