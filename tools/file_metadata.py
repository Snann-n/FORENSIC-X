# tools/file_metadata.py
import os
import datetime
from core.data_bus import data_bus

TOOL_NAME = "File Metadata"

def run(**kwargs):
    """
    Gets metadata for a given file and publishes it to the data bus.
    Expects a 'file_path' in the args dictionary.
    """
    file_path = kwargs.get("file_path")
    if not file_path or not os.path.exists(file_path):
        return "[TOOL ERROR] Please provide a valid file path."

    try:
        stat_info = os.stat(file_path)
        metadata = {
            "file_name": os.path.basename(file_path),
            "file_path": file_path,
            "size_bytes": stat_info.st_size,
            "creation_time": datetime.datetime.fromtimestamp(stat_info.st_ctime).isoformat(),
            "modification_time": datetime.datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
            "access_time": datetime.datetime.fromtimestamp(stat_info.st_atime).isoformat(),
        }

        # Publish to data bus
        data_bus.add_evidence(TOOL_NAME, "file_metadata", [metadata])

        output = f"Metadata for: {metadata['file_name']}\n"
        output += "========================================\n"
        output += f"File Size: {metadata['size_bytes']} bytes\n"
        output += f"Creation Time: {metadata['creation_time']}\n"
        output += f"Modification Time: {metadata['modification_time']}\n"
        output += f"Last Access Time: {metadata['access_time']}\n"
        
        return output

    except Exception as e:
        return f"[TOOL ERROR] An unexpected error occurred: {type(e).__name__} - {e}"
