# tools/mobile_forensics/mobile_forensics_app.py
import os
import logging
import time
from typing import List, Dict, Any, Optional
import json # For pretty printing in example usage
import tempfile
import sqlite3
import shutil

from .ufed_loader import UFEDLoader
from .axiom_parser import AXIOMParser
from .oxygen_bridge import OxygenBridge
from .chipoff_decoder import ChipOffDecoder

# Setup logging
logger = logging.getLogger(__name__)

# Define the shared evidence model structure for clarity (re-defined for self-containment)
SHARED_EVIDENCE_MODEL = {
    "source": str,
    "device": {
        "make": Optional[str],
        "model": Optional[str],
        "identifier": Optional[str]
    },
    "artifacts": [],  # list of artifact dicts, each with "type","data","path"
    "timeline": [],  # normalized timeline events: {"ts": unix_ts, "evt_type":..., "details":...}
    "summary": str,
    "ai_task_info": List[str] # suggested AI planner tasks
}

class MobileForensicsController:
    """
    Application-level controller that ties the mobile forensics backend modules together
    for GUI and AI planner interaction within FORENSIC X.
    """

    def __init__(self, logger: Optional[logging.Logger] = None) -> None:
        self.logger = logger if logger else logging.getLogger(self.__class__.__name__)
        self.logger.info("MobileForensicsController initialized.")

    def run_ufed(self, path: str) -> Dict[str, Any]:
        """
        Runs the UFEDLoader module on the given path.
        """
        self.logger.info(f"Running UFEDLoader for path: {path}")
        try:
            loader = UFEDLoader(path, self.logger)
            result = loader.parse()
            result["ai_task_info"] = ["MOBILE_UFED_PARSE"]
            self.logger.info(f"UFEDLoader finished for {path}. Summary: {result.get('summary')}")
            return result
        except Exception as e:
            self.logger.error(f"Error running UFEDLoader for {path}: {e}")
            return {**SHARED_EVIDENCE_MODEL, "source": f"ufed:{path}", "summary": f"Error: {e}"}

    def run_axiom(self, path: str) -> Dict[str, Any]:
        """
        Runs the AXIOMParser module on the given path.
        """
        self.logger.info(f"Running AXIOMParser for path: {path}")
        try:
            parser = AXIOMParser(path, self.logger)
            result = parser.parse()
            result["ai_task_info"] = ["MOBILE_AXIOM_ANALYZE"]
            self.logger.info(f"AXIOMParser finished for {path}. Summary: {result.get('summary')}")
            return result
        except Exception as e:
            self.logger.error(f"Error running AXIOMParser for {path}: {e}")
            return {**SHARED_EVIDENCE_MODEL, "source": f"axiom:{path}", "summary": f"Error: {e}"}

    def run_oxygen(self, path: str) -> Dict[str, Any]:
        """
        Runs the OxygenBridge module on the given path.
        """
        self.logger.info(f"Running OxygenBridge for path: {path}")
        try:
            bridge = OxygenBridge(path, self.logger)
            result = bridge.analyze()
            result["ai_task_info"] = ["MOBILE_OXYGEN_EXTRACT"]
            self.logger.info(f"OxygenBridge finished for {path}. Summary: {result.get('summary')}")
            return result
        except Exception as e:
            self.logger.error(f"Error running OxygenBridge for {path}: {e}")
            return {**SHARED_EVIDENCE_MODEL, "source": f"oxygen:{path}", "summary": f"Error: {e}"}

    def run_chipoff(self, path: str) -> Dict[str, Any]:
        """
        Runs the ChipOffDecoder module on the given path.
        """
        self.logger.info(f"Running ChipOffDecoder for path: {path}")
        try:
            decoder = ChipOffDecoder(path, self.logger)
            result = decoder.parse()
            result["ai_task_info"] = ["MOBILE_CHIPOFF_RECOVER"]
            self.logger.info(f"ChipOffDecoder finished for {path}. Summary: {result.get('summary')}")
            return result
        except Exception as e:
            self.logger.error(f"Error running ChipOffDecoder for {path}: {e}")
            return {**SHARED_EVIDENCE_MODEL, "source": f"chipoff:{path}", "summary": f"Error: {e}"}

    def compose_combined_report(self, evidence_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Merges multiple evidence reports into one shared model with a deduplicated,
        normalized timeline.
        """
        self.logger.info(f"Composing combined report from {len(evidence_list)} evidence sources.")
        combined_evidence = SHARED_EVIDENCE_MODEL.copy()
        combined_evidence["source"] = "combined_mobile_forensics_report"
        combined_evidence["artifacts"] = []
        combined_evidence["timeline"] = []
        combined_evidence["device"] = {"make": "Mixed", "model": "Multiple Devices", "identifier": "N/A"}
        combined_evidence["ai_task_info"] = ["MOBILE_COMBINED_REPORT_ANALYZE"]

        summaries = []
        seen_timeline_events = set() # For deduplication
        
        for evidence in evidence_list:
            if "device" in evidence and evidence["device"].get("identifier"):
                # Simple device merging strategy, just take the first real one found, or combine
                if combined_evidence["device"]["identifier"] == "N/A":
                    combined_evidence["device"].update(evidence["device"])
                elif evidence["device"]["identifier"] != combined_evidence["device"]["identifier"]:
                    combined_evidence["device"]["identifier"] += f", {evidence['device']['identifier']}"

            if "artifacts" in evidence:
                combined_evidence["artifacts"].extend(evidence["artifacts"])
            
            if "timeline" in evidence:
                for event in evidence["timeline"]:
                    # Create a hashable representation of the event for deduplication
                    event_hash = hash(f"{event.get('ts')}-{event.get('evt_type')}-{event.get('details')}")
                    if event_hash not in seen_timeline_events:
                        combined_evidence["timeline"].append(event)
                        seen_timeline_events.add(event_hash)
            
            if "summary" in evidence:
                summaries.append(evidence["summary"])

        # Sort the timeline by timestamp
        combined_evidence["timeline"] = sorted(combined_evidence["timeline"], key=lambda x: x.get("ts", 0))

        combined_evidence["summary"] = "Combined Report: " + " ".join(summaries)
        if not summaries:
            combined_evidence["summary"] = "Combined Report: No individual summaries available."
        
        self.logger.info("Combined report composed successfully.")
        return combined_evidence

# Knowledge base snippet for AI planner (illustrative, add to actual knowledge_base.json)
"""
{
    "MOBILE_UFED_PARSE": {
        "description": "Parses data from a UFED mobile forensics export. Extracts contacts, messages, call logs, and general device information.",
        "params": ["path_to_ufed_export"]
    },
    "MOBILE_AXIOM_ANALYZE": {
        "description": "Analyzes data from a Magnet AXIOM mobile forensics export. Extracts various artifacts and reconstructs timelines.",
        "params": ["path_to_axiom_export"]
    },
    "MOBILE_OXYGEN_EXTRACT": {
        "description": "Extracts and analyzes data from Oxygen Forensic Detective exports, focusing on app-specific databases like WhatsApp, Telegram, Signal.",
        "params": ["path_to_oxygen_export_data"]
    },
    "MOBILE_CHIPOFF_RECOVER": {
        "description": "Decodes and reconstructs data from raw NAND chip-off dumps, identifying partitions and attempting filesystem/app database recovery.",
        "params": ["path_to_chip_off_dump"]
    },
    "MOBILE_COMBINED_REPORT_ANALYZE": {
        "description": "Merges findings from multiple mobile forensics analyses into a single, comprehensive report with a unified timeline.",
        "params": ["list_of_evidence_reports"]
    }
}
"""

# Example usage within a main guard
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    controller_logger = logging.getLogger("MobileForensicsControllerTest")
    controller = MobileForensicsController(controller_logger)

    # --- Create dummy files for testing ---
    temp_dir = tempfile.mkdtemp(prefix="mobile_forensics_test_")

    # Dummy UFED XML
    ufed_xml_path = os.path.join(temp_dir, "ufed_export.xml")
    with open(ufed_xml_path, "w") as f:
        f.write("""
        <UFEDExport><DeviceInfo><Make>TestMake</Make><Model>TestModel</Model></DeviceInfo>
        <Messages><Message><Sender>A</Sender><Content>Ufed msg 1</Content><Timestamp>1678886400</Timestamp></Message></Messages>
        </UFEDExport>""")

    # Dummy AXIOM JSON
    axiom_json_path = os.path.join(temp_dir, "axiom_export.json")
    with open(axiom_json_path, "w") as f:
        json.dump({"device_info": {"make": "TestAxiom", "model": "Phone"}, "messages": [{"sender": "B", "content": "Axiom msg 1", "timestamp": 1678886500}]}, f)

    # Dummy Oxygen DB (WhatsApp)
    oxygen_data_path = os.path.join(temp_dir, "oxygen_data")
    os.makedirs(oxygen_data_path, exist_ok=True)
    whatsapp_db_path = os.path.join(oxygen_data_path, "msgstore.db")
    conn_wa = sqlite3.connect(whatsapp_db_path)
    cursor_wa = conn_wa.cursor()
    cursor_wa.execute("CREATE TABLE message (_id INTEGER PRIMARY KEY, key_remote_jid TEXT, data TEXT, timestamp INTEGER)")
    cursor_wa.execute("INSERT INTO message VALUES (1, '12345', 'Oxygen msg 1', 1678886600000)")
    conn_wa.commit()
    conn_wa.close()

    # Dummy Chip-Off Dump
    chipoff_dump_path = os.path.join(temp_dir, "chip_off_dump.bin")
    with open(chipoff_dump_path, 'wb') as f:
        f.write(b'EFI PART' + os.urandom(1024 * 1024 * 2)) # 2MB dummy data

    print("\n--- Running individual mobile forensics modules ---")
    ufed_result = controller.run_ufed(ufed_xml_path)
    axiom_result = controller.run_axiom(axiom_json_path)
    oxygen_result = controller.run_oxygen(oxygen_data_path)
    chipoff_result = controller.run_chipoff(chipoff_dump_path)

    print(f"\nUFED Summary: {ufed_result['summary']}")
    print(f"AXIOM Summary: {axiom_result['summary']}")
    print(f"Oxygen Summary: {oxygen_result['summary']}")
    print(f"Chip-Off Summary: {chipoff_result['summary']}")

    print("\n--- Composing combined report ---")
    combined_report = controller.compose_combined_report([ufed_result, axiom_result, oxygen_result, chipoff_result])
    print(f"Combined Report Summary: {combined_report['summary']}")
    print("Combined Report Timeline Length:", len(combined_report['timeline']))
    # print(json.dumps(combined_report, indent=2))

    # Clean up dummy files
    shutil.rmtree(temp_dir)
    print(f"\nCleaned up temporary directory: {temp_dir}")
