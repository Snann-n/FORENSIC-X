# tools/process_viewer.py
import psutil
from core.data_bus import data_bus

TOOL_NAME = "Process Viewer"

def run(**kwargs):
    """
    Gets a list of running processes, publishes them to the data bus, and returns a formatted string.
    """
    processes = []
    try:
        output = "Running Processes:\n"
        output += "==================\n"
        output += "{:<10} {:<40} {:<20}\n".format("PID", "Name", "Username")
        output += "-"*70 + "\n"
        
        for proc in psutil.process_iter(['pid', 'name', 'username']):
            try:
                proc_info = {
                    'pid': proc.info['pid'],
                    'name': proc.info['name'],
                    'username': proc.info['username'] if proc.info['username'] else "N/A"
                }
                processes.append(proc_info)
                
                output += "{:<10} {:<40} {:<20}\n".format(
                    proc_info['pid'],
                    proc_info['name'],
                    proc_info['username']
                )
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        
        # Publish to data bus
        data_bus.add_evidence(TOOL_NAME, "running_processes", processes)
        
        return output
        
    except Exception as e:
        return f"An unexpected error occurred: {type(e).__name__} - {e}"
