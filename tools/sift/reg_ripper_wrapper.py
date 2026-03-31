# tools/sift/reg_ripper_wrapper.py
from core.sift_connector import sift_connector
import re

class RegRipperWrapper:
    def __init__(self):
        self.sift_connector = sift_connector

    def _run_sift_command(self, command: str):
        if not self.sift_connector.ssh_client:
            return {"error": "Not connected to SIFT VM. Please connect first."}
        
        result = self.sift_connector.execute_command(command)
        if result.startswith("Error"):
            return {"error": result}
        return result

    def list_plugins(self):
        """
        Runs 'rip.pl -l' to list available RegRipper plugins.
        Parses output into a list of plugin names.
        """
        command = "rip.pl -l"
        raw_output = self._run_sift_command(command)

        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
        
        plugins = []
        # RegRipper's -l output usually lists plugins line by line
        # Example:
        # Plugins:
        #   plugin_name (description)
        #   another_plugin (another description)
        for line in raw_output.splitlines():
            match = re.match(r'^\s*(\w+)\s*\(.*\)', line)
            if match:
                plugins.append(match.group(1))
        return plugins

    def run_plugin(self, plugin_name: str, hive_path: str):
        """
        Runs a specific RegRipper plugin against a registry hive.
        Returns the raw output from the plugin.
        """
        command = f"rip.pl -r {hive_path} -p {plugin_name}"
        raw_output = self._run_sift_command(command)

        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
        
        return raw_output
