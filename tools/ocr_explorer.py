# tools/ocr_explorer.py
from core.data_bus import data_bus

TOOL_NAME = "OCR Explorer"

def run(**kwargs):
    """
    Retrieves OCR results from the data bus and displays them.
    """
    ocr_results = data_bus.get_evidence("ocr_results")
    
    if not ocr_results:
        return "No OCR results found in the data bus. Run the 'OCR Tool' first."
        
    output = "OCR Results from Data Bus:\n"
    output += "==========================\n\n"
    
    for i, result in enumerate(ocr_results):
        output += f"--- OCR Result {i+1} ---\n"
        output += f"  File Name: {result.get('file_name', 'N/A')}\n"
        output += f"  Extracted Text:\n"
        output += f"  ---------------\n"
        output += f"{result.get('extracted_text', 'N/A')}\n"
        output += "\n"
        
    return output
