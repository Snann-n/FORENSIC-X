# tools/process_explorer.py
from core.data_bus import data_bus

TOOL_NAME = "Process Explorer"

def run(**kwargs):
    """
    Retrieves the list of running processes from the data bus and displays them.
    """
    processes = data_bus.get_evidence("running_processes")
    
    if not processes:
        return "No process list found in the data bus. Run the 'Process Viewer' tool first."
        
    output = "Running Processes from Data Bus:\n"
    output += "================================\n\n"
    output += "{:<10} {:<40} {:<20}\n".format("PID", "Name", "Username")
    output += "-"*70 + "\n"
    
    for proc in processes:
        output += "{:<10} {:<40} {:<20}\n".format(
            proc.get('pid', 'N/A'),
            proc.get('name', 'N/A'),
            proc.get('username', 'N/A')
        )
        
    return output
