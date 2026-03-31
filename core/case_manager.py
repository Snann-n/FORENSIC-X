# core/case_manager.py
import os
import datetime
import json
import re
from .utils import get_project_root

class CaseManager:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(CaseManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, 'initialized'):  # Prevent re-initialization
            self.cases_root = os.path.join(get_project_root(), 'cases')
            os.makedirs(self.cases_root, exist_ok=True)
            self.active_case_name = None
            self.initialized = True
            print("[CaseManager] Initialized.")

    def create_case(self, case_name: str) -> (bool, str):
        """
        Creates a new case directory and a metadata file.
        Returns (success, message_or_path).
        """
        if not case_name or not re.match(r'^[a-zA-Z0-9_-]+$', case_name):
            return False, "Invalid case name. Use only letters, numbers, hyphens, and underscores."

        case_path = os.path.join(self.cases_root, case_name)
        if os.path.exists(case_path):
            return False, f"Case '{case_name}' already exists."

        try:
            os.makedirs(case_path)
            metadata = {
                "case_name": case_name,
                "created_at": datetime.datetime.now().isoformat(),
                "notes": "",
                "evidence_log": []
            }
            with open(os.path.join(case_path, 'case_metadata.json'), 'w') as f:
                json.dump(metadata, f, indent=4)
            
            self.open_case(case_name)
            return True, case_path
        except Exception as e:
            return False, f"Failed to create case directory: {e}"

    def open_case(self, case_name: str) -> bool:
        """Sets the active case."""
        case_path = os.path.join(self.cases_root, case_name)
        if os.path.isdir(case_path):
            self.active_case_name = case_name
            print(f"[CaseManager] Active case set to: {case_name}")
            return True
        return False

    def get_active_case_name(self) -> str:
        """Returns the name of the currently active case."""
        return self.active_case_name

    def get_active_case_path(self) -> str:
        """Returns the full path to the active case directory, or None."""
        if self.active_case_name:
            return os.path.join(self.cases_root, self.active_case_name)
        return None

    def list_cases(self) -> list:
        """Returns a list of all existing case names."""
        return [d for d in os.listdir(self.cases_root) if os.path.isdir(os.path.join(self.cases_root, d))]

    def add_log(self, tool_name: str, message: str):
        """Adds a log entry to the active case's metadata file."""
        if not self.active_case_name:
            return

        case_path = self.get_active_case_path()
        metadata_path = os.path.join(case_path, 'case_metadata.json')
        
        try:
            with open(metadata_path, 'r+') as f:
                metadata = json.load(f)
                log_entry = {
                    "timestamp": datetime.datetime.now().isoformat(),
                    "tool": tool_name,
                    "log": message
                }
                metadata["evidence_log"].append(log_entry)
                f.seek(0)
                json.dump(metadata, f, indent=4)
                f.truncate()
        except Exception as e:
            print(f"[CaseManager] Error adding log to case '{self.active_case_name}': {e}")


# Singleton instance
case_manager = CaseManager()
