# tools/event_log_explorer.py
from core.data_bus import data_bus

TOOL_NAME = "Event Log Explorer"

def run(**args):
    """
    Retrieves event logs from the data bus and displays them, with optional filtering.
    """
    event_logs = data_bus.get_evidence("event_logs")
    
    if not event_logs:
        return "No event logs found in the data bus. Run the 'Event Logs' tool first."
        
    filter_key = args.get("filter_key")
    filter_value = args.get("filter_value")
    
    if filter_key and filter_value:
        filtered_logs = [log for log in event_logs if log.get(filter_key) == filter_value]
    else:
        filtered_logs = event_logs
        
    output = "Event Logs from Data Bus:\n"
    output += "===========================\n\n"
    
    if not filtered_logs:
        output += "No event logs found matching the specified filter."
    else:
        for i, event in enumerate(filtered_logs):
            output += f"--- Event {i+1} ---\n"
            for key, value in event.items():
                output += f"  {key}: {value}\n"
            output += "\n"
        
    return output
