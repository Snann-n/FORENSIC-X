# tools/exif_explorer.py
from core.data_bus import data_bus

TOOL_NAME = "EXIF Explorer"

def run(**kwargs):
    """
    Retrieves EXIF data from the data bus and displays it.
    """
    exif_data = data_bus.get_evidence("exif_data")
    
    if not exif_data:
        return "No EXIF data found in the data bus. Run the 'EXIF Tool' first."
        
    output = "EXIF Data from Data Bus:\n"
    output += "==========================\n\n"
    
    for i, data in enumerate(exif_data):
        output += f"--- EXIF Data {i+1} ---\n"
        for key, value in data.items():
            output += f"  {key}: {value}\n"
        output += "\n"
        
    return output
