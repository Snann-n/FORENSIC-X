# tools/sift/bulk_extractor_wrapper.py
from core.sift_connector import sift_connector

class BulkExtractorWrapper:
    def __init__(self):
        self.sift_connector = sift_connector

    def _run_sift_command(self, command: str):
        if not self.sift_connector.ssh_client:
            return {"error": "Not connected to SIFT VM. Please connect first."}
        
        result = self.sift_connector.execute_command(command)
        if result.startswith("Error"):
            return {"error": result}
        return result

    def extract_all(self, evidence_path: str, output_directory: str):
        """
        Runs 'bulk_extractor' to extract all features from an evidence file.
        """
        command = f"bulk_extractor -o {output_directory} {evidence_path}"
        raw_output = self._run_sift_command(command)

        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
        
        return raw_output

    def extract_strings(self, evidence_path: str, output_directory: str):
        # For now, this is a placeholder that calls extract_all
        return self.extract_all(evidence_path, output_directory)

    def extract_urls(self, evidence_path: str, output_directory: str):
        # For now, this is a placeholder that calls extract_all
        return self.extract_all(evidence_path, output_directory)

    def extract_cc_data(self, evidence_path: str, output_directory: str):
        # For now, this is a placeholder that calls extract_all
        return self.extract_all(evidence_path, output_directory)

    def extract_base64(self, evidence_path: str, output_directory: str):
        # For now, this is a placeholder that calls extract_all
        return self.extract_all(evidence_path, output_directory)
