import os
import logging
import zipfile
import tempfile
import shutil
import xml.etree.ElementTree as ET
import sqlite3
import hashlib
from typing import Optional, List, Dict, Any
import time # For Unix timestamp
import json # Added to return JSON output in run()
import datetime # Added for _parse_timestamp

# Setup logging
logger = logging.getLogger(__name__)

TOOL_NAME = "UFED Loader"

def run(args: dict) -> str:
    """
    Integrates the UFEDLoader to parse a specified UFED export file or folder.

    Args:
        args (dict): A dictionary containing 'path'.

    Returns:
        str: A summary of the parsed UFED export, or an error message.
    """
    disclaimer = "[SIMULATION] This tool simulates parsing a UFED export. It can parse the structure of XML and ZIP files but uses heuristics for folder contents.\n"
    path = args.get("path")

    if not path:
        return "[TOOL ERROR] UFED Loader - Missing 'path' argument."

    try:
        loader = UFEDLoader(path, logger=logger)
        evidence = loader.parse()
        # Return the full evidence data as JSON for now. A more advanced UI would display this
        return disclaimer + json.dumps(evidence, indent=2)

    except FileNotFoundError as e:
        return f"[TOOL ERROR] UFED Loader - File not found: {e}"
    except ValueError as e:
        return f"[TOOL ERROR] UFED Loader - Invalid input: {e}"
    except Exception as e:
        logger.exception("Error running UFED Loader:")
        return f"[TOOL ERROR] UFED Loader - An unexpected error occurred: {e}"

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

class UFEDLoader:
    """
    Simulates loading and parsing data from UFED exports.
    Supports XML, folder (with SQLite), and ZIP formats.
    """

    def __init__(self, path: str, logger: Optional[logging.Logger] = None) -> None:
        if not os.path.exists(path):
            raise FileNotFoundError(f"UFED export path not found: {path}")
        self.path = path
        self.logger = logger if logger else logging.getLogger(self.__class__.__name__)
        self.logger.info(f"UFEDLoader initialized for path: {path}")

    def detect_type(self) -> str:
        """
        Detects the type of UFED export (xml, zip, or folder).
        """
        if os.path.isfile(self.path):
            if self.path.lower().endswith('.xml'):
                return "xml"
            elif self.path.lower().endswith('.zip'):
                return "zip"
        elif os.path.isdir(self.path):
            return "folder"
        raise ValueError(f"Unsupported UFED export type for path: {self.path}")

    def parse(self) -> Dict[str, Any]:
        """
        Parses the UFED export based on its detected type and returns the shared evidence model.
        """
        export_type = self.detect_type()
        self.logger.info(f"Detected UFED export type: {export_type}")

        evidence_data = SHARED_EVIDENCE_MODEL.copy()
        evidence_data["source"] = f"ufed:{self.path}"
        evidence_data["device"] = {"make": None, "model": None, "identifier": None}
        evidence_data["artifacts"] = []
        evidence_data["timeline"] = []
        evidence_data["summary"] = "No data parsed."
        parsed_data = {}

        try:
            if export_type == "xml":
                parsed_data = self._parse_xml(self.path)
            elif export_type == "folder":
                parsed_data = self._parse_folder(self.path)
            elif export_type == "zip":
                parsed_data = self._parse_zip(self.path)
            
            # Merge parsed_data into evidence_data
            if "device" in parsed_data:
                evidence_data["device"].update(parsed_data["device"])
            if "artifacts" in parsed_data:
                evidence_data["artifacts"].extend(parsed_data["artifacts"])
            if "timeline" in parsed_data:
                evidence_data["timeline"].extend(parsed_data["timeline"])
            
            evidence_data["summary"] = self._generate_summary(evidence_data["artifacts"])

        except Exception as e:
            self.logger.error(f"Error parsing UFED export {self.path}: {e}")
            evidence_data["summary"] = f"Error parsing UFED export: {e}"

        return evidence_data

    def _parse_xml(self, xml_path: str) -> Dict[str, Any]:
        """
        Parses a UFED XML export (simulated simple parsing).
        Looks for contacts, messages, calls.
        """
        self.logger.info(f"Parsing XML file: {xml_path}")
        data: Dict[str, Any] = {"artifacts": [], "timeline": [], "device": {}}
        
        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()

            # Simulate device info extraction
            device_elem = root.find(".//DeviceInfo")
            if device_elem:
                data["device"]["make"] = device_elem.findtext("Make", "Unknown")
                data["device"]["model"] = device_elem.findtext("Model", "Unknown")
                data["device"]["identifier"] = device_elem.findtext("SerialNumber", "N/A")

            # Simulate contacts parsing
            contacts = []
            for contact_elem in root.findall(".//Contact"):
                name = contact_elem.findtext("Name", "N/A")
                phone = contact_elem.findtext("PhoneNumber", "N/A")
                contacts.append({"name": name, "phone": phone})
            if contacts:
                data["artifacts"].append({"type": "contacts", "data": contacts, "path": xml_path})

            # Simulate messages parsing
            messages = []
            for msg_elem in root.findall(".//Message"):
                sender = msg_elem.findtext("Sender", "N/A")
                receiver = msg_elem.findtext("Receiver", "N/A")
                content = msg_elem.findtext("Content", "N/A")
                timestamp_str = msg_elem.findtext("Timestamp", str(int(time.time())))
                
                msg_time = self._parse_timestamp(timestamp_str)
                messages.append({"sender": sender, "receiver": receiver, "content": content, "timestamp": msg_time})
                data["timeline"].append({"ts": msg_time, "evt_type": "message", "details": f"Msg: {content[:50]} from {sender}"})
            if messages:
                data["artifacts"].append({"type": "messages", "data": messages, "path": xml_path})

            # Simulate call logs parsing
            calls = []
            for call_elem in root.findall(".//Call"):
                number = call_elem.findtext("Number", "N/A")
                direction = call_elem.findtext("Direction", "N/A")
                duration = call_elem.findtext("Duration", "0")
                timestamp_str = call_elem.findtext("Timestamp", str(int(time.time())))

                call_time = self._parse_timestamp(timestamp_str)
                calls.append({"number": number, "direction": direction, "duration": duration, "timestamp": call_time})
                data["timeline"].append({"ts": call_time, "evt_type": "call", "details": f"Call: {direction} {number}"})
            if calls:
                data["artifacts"].append({"type": "calls", "data": calls, "path": xml_path})

        except ET.ParseError as e:
            self.logger.error(f"XML parsing error in {xml_path}: {e}")
            raise ValueError(f"Invalid XML format: {e}")
        except Exception as e:
            self.logger.error(f"Error processing XML {xml_path}: {e}")
            raise

        self.logger.info(f"Finished parsing XML: {xml_path}")
        return data

    def _parse_folder(self, folder_path: str) -> Dict[str, Any]:
        """
        Scans a UFED export folder for SQLite database files related to
        WhatsApp, contacts, or call logs and simulates parsing them.
        """
        self.logger.info(f"Scanning folder for SQLite databases: {folder_path}")
        data: Dict[str, Any] = {"artifacts": [], "timeline": []}
        
        # Simulate finding and parsing SQLite files
        for root, _, files in os.walk(folder_path):
            for file in files:
                if file.lower().endswith('.db'):
                    db_path = os.path.join(root, file)
                    if "whatsapp" in file.lower():
                        self.logger.info(f"Simulating WhatsApp DB parsing: {db_path}")
                        # TODO: Plug in actual WhatsApp SQLite parsing logic here.
                        # For now, just a placeholder artifact.
                        data["artifacts"].append({
                            "type": "whatsapp_db_found",
                            "data": {"message": f"Simulated WhatsApp DB content from {file}"},
                            "path": db_path
                        })
                        data["timeline"].append({"ts": int(time.time()), "evt_type": "whatsapp_scan", "details": f"WhatsApp DB found: {file}"})
                    elif "contacts" in file.lower():
                        self.logger.info(f"Simulating Contacts DB parsing: {db_path}")
                        data["artifacts"].append({
                            "type": "contacts_db_found",
                            "data": {"message": f"Simulated Contacts DB content from {file}"},
                            "path": db_path
                        })
                        data["timeline"].append({"ts": int(time.time()), "evt_type": "contacts_scan", "details": f"Contacts DB found: {file}"})
                    elif "calllog" in file.lower():
                        self.logger.info(f"Simulating Call Log DB parsing: {db_path}")
                        data["artifacts"].append({
                            "type": "calllog_db_found",
                            "data": {"message": f"Simulated Call Log DB content from {file}"},
                            "path": db_path
                        })
                        data["timeline"].append({"ts": int(time.time()), "evt_type": "calllog_scan", "details": f"Call Log DB found: {file}"})
        self.logger.info(f"Finished scanning folder: {folder_path}")
        return data

    def _parse_zip(self, zip_path: str) -> Dict[str, Any]:
        """
        Extracts UFED zip export to a temporary directory and parses it.
        """
        self.logger.info(f"Extracting ZIP file: {zip_path}")
        temp_dir = None
        try:
            temp_dir = tempfile.mkdtemp(prefix="ufed_extract_")
            with zipfile.ZipFile(zip_path, 'r') as zf:
                zf.extractall(temp_dir)
            
            # Recursively call parse on the extracted folder
            # This is a simplification; a real UFED zip might have a specific structure.
            self.logger.info(f"Parsing extracted folder: {temp_dir}")
            extracted_data = self._parse_folder(temp_dir)
            extracted_data["source"] = f"ufed:{zip_path}" # Update source to original zip
            return extracted_data
        except zipfile.BadZipFile as e:
            self.logger.error(f"Bad ZIP file {zip_path}: {e}")
            raise ValueError(f"Invalid ZIP file: {e}")
        except Exception as e:
            self.logger.error(f"Error extracting or parsing ZIP {zip_path}: {e}")
            raise
        finally:
            if temp_dir and os.path.exists(temp_dir):
                self.logger.info(f"Cleaning up temporary directory: {temp_dir}")
                shutil.rmtree(temp_dir)
        self.logger.info(f"Finished parsing ZIP: {zip_path}")
        return {}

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
            elif "whatsapp" in artifact["type"]:
                summary_parts.append("WhatsApp data")
            elif "contacts_db" in artifact["type"]:
                summary_parts.append("contact database")
            elif "calllog_db" in artifact["type"]:
                summary_parts.append("call log database")
        
        if summary_parts:
            return f"UFED export contained: {', '.join(summary_parts)}."
        return "UFED export contained no recognized artifacts."

    def _parse_timestamp(self, timestamp_str: str) -> int:
        """
        Parses a timestamp string into a Unix epoch integer.
        Handles various formats or returns current time on error.
        """
        try:
            # Attempt to parse as an integer (Unix timestamp)
            return int(timestamp_str)
        except ValueError:
            # Attempt to parse common datetime strings
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"):
                try:
                    dt_obj = datetime.datetime.strptime(timestamp_str, fmt)
                    return int(dt_obj.timestamp())
                except ValueError:
                    continue
            self.logger.warning(f"Could not parse timestamp '{timestamp_str}'. Using current time.")
            return int(time.time())

# Example usage within a main guard
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_logger = logging.getLogger("UFEDLoaderTest")

    # --- Test XML File ---
    print("\n--- Testing XML parsing ---")
    dummy_xml_content = """
    <UFEDExport>
        <DeviceInfo>
            <Make>Samsung</Make>
            <Model>Galaxy S20</Model>
            <SerialNumber>12345ABCDE</SerialNumber>
        </DeviceInfo>
        <Contacts>
            <Contact><Name>John Doe</Name><PhoneNumber>111-222-3333</PhoneNumber></Contact>
            <Contact><Name>Jane Smith</Name><PhoneNumber>444-555-6666</PhoneNumber></Contact>
        </Contacts>
        <Messages>
            <Message><Sender>John Doe</Sender><Receiver>Me</Receiver><Content>Hello!</Content><Timestamp>1678886400</Timestamp></Message>
            <Message><Sender>Me</Sender><Receiver>Jane Smith</Receiver><Content>Hi Jane</Content><Timestamp>1678886460</Timestamp></Message>
        </Messages>
        <CallLogs>
            <Call><Number>111-222-3333</Number><Direction>Outgoing</Direction><Duration>60</Duration><Timestamp>1678886500</Timestamp></Call>
        </CallLogs>
    </UFEDExport>
    """
    with tempfile.NamedTemporaryFile(suffix=".xml", mode="w", delete=False) as f:
        f.write(dummy_xml_content)
        xml_test_path = f.name
    
    try:
        ufed_xml_loader = UFEDLoader(xml_test_path, logger=test_logger)
        xml_evidence = ufed_xml_loader.parse()
        print(f"XML Parse Result: {xml_evidence['summary']}")
        # print(json.dumps(xml_evidence, indent=2))
    except Exception as e:
        print(f"XML Test Error: {e}")
    finally:
        os.remove(xml_test_path)

    # --- Test Folder Parsing ---
    print("\n--- Testing Folder parsing ---")
    dummy_folder_path = tempfile.mkdtemp(prefix="ufed_folder_")
    # Simulate some DB files
    with open(os.path.join(dummy_folder_path, "whatsapp.db"), "w") as f: f.write("dummy whatsapp db")
    with open(os.path.join(dummy_folder_path, "contacts.db"), "w") as f: f.write("dummy contacts db")
    with open(os.path.join(dummy_folder_path, "other.txt"), "w") as f: f.write("some other file")

    try:
        ufed_folder_loader = UFEDLoader(dummy_folder_path, logger=test_logger)
        folder_evidence = ufed_folder_loader.parse()
        print(f"Folder Parse Result: {folder_evidence['summary']}")
        # print(json.dumps(folder_evidence, indent=2))
    except Exception as e:
        print(f"Folder Test Error: {e}")
    finally:
        shutil.rmtree(dummy_folder_path)

    # --- Test ZIP Parsing ---
    print("\n--- Testing ZIP parsing ---")
    dummy_zip_path = tempfile.NamedTemporaryFile(suffix=".zip", delete=False).name
    with zipfile.ZipFile(dummy_zip_path, 'w') as zf:
        zf.writestr("data.xml", dummy_xml_content)
        zf.writestr("another_folder/whatsapp.db", "dummy whatsapp db in zip")

    try:
        ufed_zip_loader = UFEDLoader(dummy_zip_path, logger=test_logger)
        zip_evidence = ufed_zip_loader.parse()
        print(f"ZIP Parse Result: {zip_evidence['summary']}")
        # print(json.dumps(zip_evidence, indent=2))
    except Exception as e:
        print(f"ZIP Test Error: {e}")
    finally:
        os.remove(dummy_zip_path)