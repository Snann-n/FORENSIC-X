# tools/sift/plaso_wrapper.py
from core.sift_connector import sift_connector
import re
import csv
from core.data_bus import data_bus

class PlasoWrapper:
    def __init__(self):
        self.sift_connector = sift_connector

    def _run_sift_command(self, command: str):
        if not self.sift_connector.ssh_client:
            return {"error": "Not connected to SIFT VM. Please connect first."}
        
        result = self.sift_connector.execute_command(command)
        if result.startswith("Error"):
            return {"error": result}
        return result

    def create_timeline(self, evidence_path: str, output_path: str):
        """
        Runs 'log2timeline.py' to create a Plaso storage file.
        """
        command = f"log2timeline.py -f all {evidence_path} {output_path}"
        raw_output = self._run_sift_command(command)

        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
        
        return raw_output

    def parse_timeline(self, plaso_storage_file: str):
        """
        Runs 'psteal.py' to extract events, parses them, and adds them to the data bus.
        """
        command = f"psteal.py --source {plaso_storage_file} -o tsv"
        raw_output = self._run_sift_command(command)

        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
        
        if not raw_output or not raw_output.strip():
            return {"error": "psteal.py produced no output."}

        try:
            events = []
            # Use a CSV reader with a tab delimiter to parse the output
            reader = csv.reader(raw_output.strip().splitlines(), delimiter='\t')
            
            # Read the header row
            header = next(reader)
            
            for row in reader:
                if not row: continue # Skip empty rows
                
                event_dict = dict(zip(header, row))
                
                # Combine date and time for a single timestamp field 'ts'
                # and ensure it's in a format that the timeline window can parse.
                iso_ts = f"{event_dict.get('date')}T{event_dict.get('time')}"
                
                # Create a more structured event for the data bus
                timeline_event = {
                    "ts": iso_ts,
                    "source": "plaso",
                    "evt_type": event_dict.get("sourcetype", "N/A"),
                    "short": event_dict.get("short", ""),
                    "details": event_dict.get("desc", ""),
                    "raw_event": event_dict
                }
                events.append(timeline_event)

            if not events:
                return "psteal.py ran but no events could be parsed."

            # Publish to data bus
            data_bus.add_evidence("plaso", "timeline", events)
            
            return f"Successfully parsed and added {len(events)} events from Plaso to the timeline."

        except Exception as e:
            error_msg = f"Error parsing psteal output: {e}\n\nRaw Output:\n{raw_output[:500]}..."
            self.sift_connector.logger.error(error_msg)
            return {"error": error_msg}
