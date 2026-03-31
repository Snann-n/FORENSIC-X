# tools/ocr_tool.py
import os
import pytesseract
from PIL import Image
from core.data_bus import data_bus

TOOL_NAME = "OCR Tool"

# You may need to set the path to the Tesseract executable explicitly
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def run(**kwargs):
    """
    Performs OCR on an image file to extract text and publishes it to the data bus.
    Expects a 'file_path' in the args dictionary.
    """
    file_path = kwargs.get("file_path")
    if not file_path or not os.path.exists(file_path):
        return "[TOOL ERROR] Please provide a valid file path for OCR."

    try:
        text = pytesseract.image_to_string(Image.open(file_path))
        
        if not text.strip():
            return "OCR could not detect any text in the image."
            
        ocr_data = {
            "file_name": os.path.basename(file_path),
            "file_path": file_path,
            "extracted_text": text
        }
        
        # Publish to data bus
        data_bus.add_evidence(TOOL_NAME, "ocr_results", [ocr_data])
            
        output = f"OCR Result for: {ocr_data['file_name']}\n"
        output += "========================================\n"
        output += text
        
        return output

    except pytesseract.TesseractNotFoundError:
        return "[TOOL ERROR] Tesseract is not installed or not in your PATH."
    except Exception as e:
        return f"[TOOL ERROR] An unexpected error occurred: {type(e).__name__} - {e}"
