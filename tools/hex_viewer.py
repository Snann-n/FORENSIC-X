# tools/hex_viewer.py
import os

TOOL_NAME = "Hex Viewer"

def run(**kwargs):
    """
    Displays a hex dump of a file.
    Expects a 'file_path' in the args dictionary.
    """
    file_path = kwargs.get("file_path")
    if not file_path or not os.path.exists(file_path):
        return "Please provide a valid file path. Usage: hex view <file_path>"

    try:
        output = f"Hex dump for: {os.path.basename(file_path)}\n"
        output += "========================================\n"
        output += "Offset      Hex                                       ASCII\n"
        output += "------------------------------------------------------------------\n"

        with open(file_path, 'rb') as f:
            offset = 0
            chunk_size = 16
            for chunk in iter(lambda: f.read(chunk_size), b''):
                # Format the offset
                output += f"{offset:08x}    "
                
                # Format the hex values
                hex_part = ' '.join(f"{b:02x}" for b in chunk)
                output += f"{hex_part:<48}    "
                
                # Format the ASCII representation
                ascii_part = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
                output += f"{ascii_part}\n"
                
                offset += chunk_size
                
                # Limit the output for large files
                if offset > 4096:
                    output += "\n... (file truncated) ..."
                    break
        
        return output

    except Exception as e:
        return f"An unexpected error occurred: {type(e).__name__} - {e}"
