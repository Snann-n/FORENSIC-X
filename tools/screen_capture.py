# tools/screen_capture.py
from PIL import ImageGrab
import os

TOOL_NAME = "Screen Capture"

def run(**kwargs):
    """
    Captures the screen and saves it to a file.
    Expects a 'file_path' in the args dictionary.
    """
    file_path = kwargs.get("file_path")
    if not file_path:
        # Default to a file in the user's Pictures folder if no path is given
        pictures_folder = os.path.join(os.path.expanduser("~"), "Pictures")
        if not os.path.exists(pictures_folder):
            os.makedirs(pictures_folder)
        file_path = os.path.join(pictures_folder, "forensic_x_capture.png")

    try:
        screenshot = ImageGrab.grab()
        screenshot.save(file_path, "PNG")
        
        return f"Screenshot saved to: {file_path}"

    except Exception as e:
        return f"An unexpected error occurred: {type(e).__name__} - {e}"
