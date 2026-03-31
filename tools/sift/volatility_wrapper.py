# tools/sift/volatility_wrapper.py
import json
from core.sift_connector import sift_connector
from core.data_bus import data_bus

class VolatilityWrapper:
    def __init__(self):
        self.sift_connector = sift_connector

    def _run_volatility_command(self, command: str):
        if not self.sift_connector.ssh_client:
            return {"error": "Not connected to SIFT VM. Please connect first."}
        
        result = self.sift_connector.execute_command(command)
        if result.startswith("Error"):
            return {"error": result}
        return result

    def list_processes(self, memory_image_path: str):
        """
        Runs 'vol.py pslist' to list processes from a memory image.
        Returns parsed JSON output.
        """
        # Assuming Volatility3 is installed as 'vol.py' on SIFT VM
        # and imageinfo is not strictly necessary if profile is determined automatically
        command = f"vol.py -f {memory_image_path} windows.pslist --output-format json --output json"
        raw_output = self._run_volatility_command(command)
        
        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
        
        try:
            data = json.loads(raw_output)
            processes = []
            for item in data.get('layer_name', {}).get('plugins', {}).get('pslist', {}).get('rows', []):
                processes.append({
                    "pid": item.get('PID'),
                    "ppid": item.get('PPID'),
                    "name": item.get('ImageFileName'),
                    "threads": item.get('Threads'),
                    "handles": item.get('Handles'),
                })
            return processes
        except json.JSONDecodeError as e:
            return {"error": f"Failed to parse Volatility JSON output: {e}\nRaw output: {raw_output}"}
        except Exception as e:
            return {"error": f"An unexpected error occurred during Volatility pslist parsing: {e}"}

    # Placeholder for other Volatility functions
    def dump_process(self, memory_image_path: str, pid: int):
        command = f"vol.py -f {memory_image_path} windows.proc_dump --pid {pid} --output-format json --output json"
        raw_output = self._run_volatility_command(command)
        return raw_output

    def scan_malware_plugins(self, memory_image_path: str):
        command = f"vol.py -f {memory_image_path} windows.malfind,windows.dlllist --output-format json --output json"
        raw_output = self._run_volatility_command(command)
        return raw_output

    def run_timeliner(self, memory_image_path: str):
        """
        Runs 'vol.py timeliner' to aggregate temporal data, and adds it to the data bus.
        """
        command = f"vol.py -f {memory_image_path} windows.timeliner --output-format json --output json"
        raw_output = self._run_volatility_command(command)

        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
            
        try:
            data = json.loads(raw_output)
            events = []
            rows = data.get('layer_name', {}).get('plugins', {}).get('timeliner', {}).get('rows', [])
            for item in rows:
                # Create a more structured event for the data bus
                timeline_event = {
                    "ts": item.get('Date'),
                    "source": "volatility",
                    "evt_type": item.get('Plugin'),
                    "short": item.get('Description'),
                    "details": f"Plugin: {item.get('Plugin')}, Description: {item.get('Description')}",
                    "raw_event": item
                }
                events.append(timeline_event)
            
            if not events:
                return "Timeliner ran but no events could be parsed."

            # Publish to data bus
            data_bus.add_evidence("volatility", "timeline", events)
            
            return f"Successfully parsed and added {len(events)} events from Volatility's timeliner to the timeline."

        except json.JSONDecodeError as e:
            return {"error": f"Failed to parse Volatility JSON output: {e}\nRaw output: {raw_output}"}
        except Exception as e:
            return {"error": f"An unexpected error occurred during Volatility timeliner parsing: {e}"}

    def netscan(self, memory_image_path: str):
        """
        Runs 'vol.py netscan' to list network connections from a memory image.
        Returns parsed JSON output.
        """
        command = f"vol.py -f {memory_image_path} windows.netscan --output-format json --output json"
        raw_output = self._run_volatility_command(command)
        
        if isinstance(raw_output, dict) and "error" in raw_output:
            return raw_output
        
        try:
            data = json.loads(raw_output)
            connections = []
            rows = data.get('layer_name', {}).get('plugins', {}).get('netscan', {}).get('rows', [])
            for item in rows:
                connections.append({
                    "protocol": item.get('Protocol'),
                    "local_addr": item.get('LocalAddress'),
                    "local_port": item.get('LocalPort'),
                    "foreign_addr": item.get('ForeignAddress'),
                    "foreign_port": item.get('ForeignPort'),
                    "state": item.get('State'),
                    "pid": item.get('PID'),
                    "owner": item.get('Owner'),
                    "created": item.get('Created'),
                })
            return connections
        except json.JSONDecodeError as e:
            return {"error": f"Failed to parse Volatility JSON output: {e}\nRaw output: {raw_output}"}
        except Exception as e:
            return {"error": f"An unexpected error occurred during Volatility netscan parsing: {e}"}
