# tools/registry_explorer.py
from core.data_bus import data_bus

TOOL_NAME = "Registry Explorer"

def run(**kwargs):
    """
    Retrieves registry data from the data bus and displays it.
    """
    run_keys = data_bus.get_evidence("run_keys")
    recent_docs = data_bus.get_evidence("recent_docs")
    
    if not run_keys and not recent_docs:
        return "No registry data found in the data bus. Run the 'Registry Hunter' tool first."
        
    output = "Registry Data from Data Bus:\n"
    output += "===========================\n\n"
    
    if run_keys:
        output += "--- Run Keys ---\n"
        for item in run_keys:
            output += f"  Path: {item.get('key_path', 'N/A')}\n"
            output += f"  Name: {item.get('value_name', 'N/A')}\n"
            output += f"  Data: {item.get('value_data', 'N/A')}\n\n"
            
    if recent_docs:
        output += "--- Recent Docs ---\n"
        for item in recent_docs:
            output += f"  Path: {item.get('key_path', 'N/A')}\n"
            output += f"  Name: {item.get('value_name', 'N/A')}\n"
            output += f"  Data: {item.get('value_data', 'N/A')}\n\n"
        
    return output
