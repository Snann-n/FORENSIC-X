# tools/exif_tool.py
import os
from PIL import Image
from PIL.ExifTags import TAGS
from core.data_bus import data_bus

TOOL_NAME = "EXIF Tool"

def run(**kwargs):
    """
    Extracts EXIF metadata from an image file and publishes it to the data bus.
    Expects a 'file_path' in the args dictionary.
    """
    file_path = kwargs.get("file_path")
    if not file_path or not os.path.exists(file_path):
        return "[TOOL ERROR] Please provide a valid file path."

    try:
        image = Image.open(file_path)
        exif_data_raw = image._getexif()

        if not exif_data_raw:
            return "No EXIF metadata found in the image."

        exif_data = {}
        for tag_id, value in exif_data_raw.items():
            tag_name = TAGS.get(tag_id, tag_id)
            # Decode bytes value if necessary
            if isinstance(value, bytes):
                try:
                    value = value.decode('utf-8', errors='ignore')
                except:
                    value = repr(value) # show raw bytes if decoding fails
            exif_data[tag_name] = value
            
        # Publish to data bus
        data_bus.add_evidence(TOOL_NAME, "exif_data", [exif_data])

        output = f"EXIF Metadata for: {os.path.basename(file_path)}\n"
        output += "========================================\n"

        for tag_name, value in exif_data.items():
            output += f"{tag_name:25}: {value}\n"
        
        return output

    except Exception as e:
        return f"[TOOL ERROR] An unexpected error occurred: {type(e).__name__} - {e}"
