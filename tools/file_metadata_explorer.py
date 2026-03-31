# tools/file_metadata_explorer.py
from core.data_bus import data_bus

TOOL_NAME = "File Metadata Explorer"

def run(**kwargs):
    """
    Retrieves file metadata from the data bus and displays it.
    """
    file_metadata = data_bus.get_evidence("file_metadata")
    
    if not file_metadata:
        return "No file metadata found in the data bus. Run the 'File Metadata' tool first."
        
    output = "File Metadata from Data Bus:\n"
    output += "==============================\n\n"
    
    for i, metadata in enumerate(file_metadata):
        output += f"--- File {i+1} ---\n"
        output += f"  File Name: {metadata.get('file_name', 'N/A')}\n"
        output += f"  File Path: {metadata.get('file_path', 'N/A')}\n"
        output += f"  Size: {metadata.get('size_bytes', 'N/A')} bytes\n"
        output += f"  Creation Time: {metadata.get('creation_time', 'N/A')}\n"
        output += f"  Modification Time: {metadata.get('modification_time', 'N/A')}\n"
        output += f"  Access Time: {metadata.get('access_time', 'N/A')}\n"
        output += "\n"
        
    return output
