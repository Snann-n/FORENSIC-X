import subprocess
import os
import logging
import json
import time
from typing import Optional, List, Dict, Any
import datetime # Added for _parse_timestamp

# Setup logging
logger = logging.getLogger(__name__)

TOOL_NAME = "AXIOM Parser"

def run(args: dict) -> str:
    """
    Integrates the AXIOMParser to parse a specified AXIOM export file.

    Args:
        args (dict): A dictionary containing 'file_path'.

    Returns:
        str: A summary of the parsed AXIOM export, or an error message.
    """
    disclaimer = "[SIMULATION] This tool provides a simulated output for demonstration purposes. It stubs .case file parsing and uses a simplified model for .json files.\n"
    file_path = args.get("file_path")

    if not file_path:
        return "[TOOL ERROR] AXIOM Parser - Missing 'file_path' argument."

    try:
        parser = AXIOMParser(file_path, logger=logger)
        evidence = parser.parse()
        # Return the full evidence data as JSON for now. A more advanced UI would display this
        return disclaimer + json.dumps(evidence, indent=2) 

    except FileNotFoundError as e:
        return f"[TOOL ERROR] AXIOM Parser - File not found: {e}"
    except ValueError as e:
        return f"[TOOL ERROR] AXIOM Parser - Invalid input: {e}"
    except Exception as e:
        logger.exception("Error running AXIOM Parser:")
        return f"[TOOL ERROR] AXIOM Parser - An unexpected error occurred: {e}"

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

class AXIOMParser:
    """
    Simulates parsing data from Magnet AXIOM exports.
    Supports .json (simulated) and .case (stubbed) formats.
    """

    def __init__(self, path: str, logger: Optional[logging.Logger] = None) -> None:
        if not os.path.exists(path):
            raise FileNotFoundError(f"AXIOM export path not found: {path}")
        self.path = path
        self.logger = logger if logger else logging.getLogger(self.__class__.__name__)
        self.logger.info(f"AXIOMParser initialized for path: {path}")

    def parse(self) -> Dict[str, Any]:
        """
        Parses the AXIOM export and returns the shared evidence model.
        """
        evidence_data = SHARED_EVIDENCE_MODEL.copy()
        evidence_data["source"] = f"axiom:{self.path}"
        evidence_data["device"] = {"make": None, "model": None, "identifier": None}
        evidence_data["artifacts"] = []
        evidence_data["timeline"] = []
        evidence_data["summary"] = "No data parsed."

        try:
            if self.path.lower().endswith('.json'):
                parsed_data = self._parse_json(self.path)
            elif self.path.lower().endswith('.case'):
                parsed_data = self._parse_case(self.path)
            else:
                raise ValueError(f"Unsupported AXIOM export type for path: {self.path}")
            
            # Merge parsed_data into evidence_data
            if "device" in parsed_data:
                evidence_data["device"].update(parsed_data["device"])
            if "artifacts" in parsed_data:
                evidence_data["artifacts"].extend(parsed_data["artifacts"])
            if "timeline" in parsed_data:
                # Normalize timestamps to UNIX epoch
                normalized_timeline = self._normalize_timestamps(parsed_data["timeline"])
                evidence_data["timeline"].extend(normalized_timeline)
            
            evidence_data["summary"] = self._generate_summary(evidence_data["artifacts"])

        except Exception as e:
            self.logger.error(f"Error parsing AXIOM export {self.path}: {e}")
            evidence_data["summary"] = f"Error parsing AXIOM export: {e}"

        return evidence_data

    def _parse_json(self, json_path: str) -> Dict[str, Any]:
        """
        Loads and maps fields from a simulated AXIOM JSON export into the shared evidence model.
        """
        self.logger.info(f"Parsing JSON file: {json_path}")
        data: Dict[str, Any] = {"artifacts": [], "timeline": []}

        with open(json_path, 'r', encoding='utf-8') as f:
            axiom_json = json.load(f)

        # Simulate device info
        device_info = axiom_json.get("device_info", {})
        data["device"] = { # Re-initialize as it was just None
            "make": device_info.get("make"),
            "model": device_info.get("model"),
            "identifier": device_info.get("serial")
        }


        # Simulate artifact mapping
        if "contacts" in axiom_json:
            data["artifacts"].append({"type": "contacts", "data": axiom_json["contacts"], "path": json_path})
            for contact in axiom_json["contacts"]:
                data["timeline"].append({"ts": int(time.time()), "evt_type": "contact_added", "details": f"Contact: {contact.get('name')}"})

        if "messages" in axiom_json:
            data["artifacts"].append({"type": "messages", "data": axiom_json["messages"], "path": json_path})
            for msg in axiom_json["messages"]:
                ts = self._parse_timestamp(msg.get("timestamp", int(time.time())))
                data["timeline"].append({"ts": ts, "evt_type": "message", "details": f"Msg: {msg.get('content', '')[:50]}"})

        if "call_logs" in axiom_json:
            data["artifacts"].append({"type": "calls", "data": axiom_json["call_logs"], "path": json_path})
            for call in axiom_json["call_logs"]:
                ts = self._parse_timestamp(call.get("timestamp", int(time.time())))
                data["timeline"].append({"ts": ts, "evt_type": "call", "details": f"Call: {call.get('type')} {call.get('number')}"})
        
        # Simulate reconstructing deleted markers
        if axiom_json.get("deleted_flags"):
            data["artifacts"].append({"type": "deleted_markers", "data": axiom_json["deleted_flags"], "path": json_path})
            data["timeline"].append({"ts": int(time.time()), "evt_type": "deleted_artifacts", "details": f"Detected {len(axiom_json['deleted_flags'])} deleted markers."})

        self.logger.info(f"Finished parsing JSON: {json_path}")
        return data

    def _parse_case(self, case_path: str) -> Dict[str, Any]:
        """
        Stub for parsing AXIOM .case files.
        TODO: This would typically require the Magnet AXIOM SDK or a deep understanding
              of the .case file format, which is proprietary.
        """
        self.logger.warning(f"Simulating parsing for AXIOM .case file: {case_path}")
        # In a real scenario, you'd use a vendor SDK here
        # Example: axiom_sdk.CaseFile(case_path).get_artifacts()
        
        # Simulate some data being found
        simulated_data: Dict[str, Any] = {
            "device": {"make": "Simulated", "model": "AXIOM Phone", "identifier": "AXIOM-CASE-123"},
            "artifacts": [
                {"type": "note", "data": "Simulated data from AXIOM .case file.", "path": case_path}
            ],
            "timeline": [
                {"ts": int(time.time()), "evt_type": "case_scan", "details": "AXIOM case file scanned (simulated)."}
            ]
        }
        self.logger.info(f"Finished simulating AXIOM .case parsing: {case_path}")
        return simulated_data

    def _normalize_timestamps(self, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Ensures all timestamps in the timeline are Unix epoch integers.
        """
        normalized_events = []
        for event in events:
            if "ts" in event:
                event["ts"] = self._parse_timestamp(event["ts"])
            normalized_events.append(event)
        return normalized_events

    def _generate_summary(self, artifacts: List[Dict[str, Any]]) -> str:
        """Generates a short summary from the parsed artifacts."""
        summary_parts = []
        for artifact in artifacts:
            if artifact["type"] == "contacts":
                summary_parts.append(f"{len(artifact['data'])} contacts")
            elif artifact["type"] == "messages":
                summary_parts.append(f"{len(artifact['data'])} messages")
            elif artifact["type"] == "calls":
                summary_parts.append(f"{len(artifact['data'])} calls")
            elif artifact["type"] == "deleted_markers":
                summary_parts.append(f"{len(artifact['data'])} deleted markers")
            elif artifact["type"] == "note" and "AXIOM" in artifact.get("data", {}).get("message", ""):
                summary_parts.append("AXIOM case notes")
        
        if summary_parts:
            return f"AXIOM export contained: {', '.join(summary_parts)}."
        return "AXIOM export contained no recognized artifacts."
    
    def _parse_timestamp(self, timestamp_val: Any) -> int:
        """
        Parses various timestamp formats into a Unix epoch integer.
        Handles int (already epoch), float (epoch with milliseconds), or string.
        """
        if isinstance(timestamp_val, (int, float)):
            return int(timestamp_val)
        elif isinstance(timestamp_val, str):
            try:
                # Attempt to parse as common datetime strings
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S.%f"):
                    try:
                        dt_obj = datetime.datetime.strptime(timestamp_val, fmt)
                        return int(dt_obj.timestamp())
                    except ValueError:
                        continue
                self.logger.warning(f"Could not parse string timestamp '{timestamp_val}'. Using current time.")
                return int(time.time())
            except Exception:
                self.logger.warning(f"Error parsing string timestamp '{timestamp_val}'. Using current time.")
                return int(time.time())
        else:
            self.logger.warning(f"Unsupported timestamp type '{type(timestamp_val)}'. Using current time.")
            return int(time.time())

# Example usage within a main guard
if __name__ == "__main__":
    import datetime
    import tempfile
    logging.basicConfig(level=logging.INFO)
    test_logger = logging.getLogger("AXIOMParserTest")

    # --- Test JSON File ---
    print("\n--- Testing JSON parsing ---")
    dummy_json_content = {
        "device_info": {"make": "Apple", "model": "iPhone X", "serial": "AXIOM-SN-001"},
        "contacts": [
            {"name": "Alice", "phone": "111-222-3333"},
            {"name": "Bob", "phone": "444-555-6666"}
        ],
        "messages": [
            {"sender": "Alice", "content": "Hi there!", "timestamp": "2023-01-15 10:00:00"},
            {"sender": "Bob", "content": "Hello!", "timestamp": 1673802100} # Unix timestamp
        ],
        "call_logs": [
            {"type": "Incoming", "number": "111-222-3333", "timestamp": "2023-01-15 10:05:00"}
        ],
        "deleted_flags": [
            {"type": "message", "timestamp": int(time.time()), "id": "msg-del-001"}
        ]
    }
    with tempfile.NamedTemporaryFile(suffix=".json", mode="w", delete=False) as f:
        json.dump(dummy_json_content, f)
        json_test_path = f.name
    
    try:
        axiom_json_parser = AXIOMParser(json_test_path, logger=test_logger)
        json_evidence = axiom_json_parser.parse()
        print(f"JSON Parse Result: {json_evidence['summary']}")
        # print(json.dumps(json_evidence, indent=2))
    except Exception as e:
        print(f"JSON Test Error: {e}")
    finally:
        os.remove(json_test_path)

    # --- Test .case File (stubbed) ---
    print("\n--- Testing .case parsing (stubbed) ---")
    dummy_case_path = os.path.join(tempfile.gettempdir(), "dummy.case")
    # Create a dummy file as placeholder for .case
    with open(dummy_case_path, "w") as f:
        f.write("This is a dummy .case file content.")

    try:
        axiom_case_parser = AXIOMParser(dummy_case_path, logger=test_logger)
        case_evidence = axiom_case_parser.parse()
        print(f".case Parse Result: {case_evidence['summary']}")
        # print(json.dumps(case_evidence, indent=2))
    except Exception as e:
        print(f".case Test Error: {e}")
    finally:
        os.remove(dummy_case_path)