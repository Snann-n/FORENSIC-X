# tools/file_hash_explorer.py
from core.data_bus import data_bus

TOOL_NAME = "File Hash Explorer"

def run(**kwargs):
    """
    Retrieves file hashes from the data bus and displays them.
    """
    file_hashes = data_bus.get_evidence("file_hashes")
    
    if not file_hashes:
        return "No file hashes found in the data bus. Run the 'File Hash Generator' tool first."
        
    output = "File Hashes from Data Bus:\n"
    output += "===========================\n\n"
    
    for i, hash_data in enumerate(file_hashes):
        output += f"--- Hash {i+1} ---\n"
        output += f"  File Name: {hash_data.get('file_name', 'N/A')}\n"
        output += f"  Algorithm: {hash_data.get('algorithm', 'N/A')}\n"
        output += f"  Hash: {hash_data.get('hash', 'N/A')}\n"
        output += "\n"
        
    return output
