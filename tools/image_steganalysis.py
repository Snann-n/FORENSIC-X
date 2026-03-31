# tools/image_steganalysis.py
import os
import json
import datetime
from PIL import Image
from core.utils import get_project_root
from core.reporting import generate_html_report

TOOL_NAME = "Image Steganalysis"



def extract_message(image_path):
    """
    Extracts a hidden message from an image using LSB steganography.
    """
    img = Image.open(image_path)
    if img.mode not in ['RGB', 'RGBA']:
        img = img.convert('RGB')

    binary_message = ""
    for pixel in img.getdata():
        for channel in pixel[:3]: # Extract from R, G, B
            binary_message += str(channel & 1)
            
    # Search for terminator
    terminator_index = binary_message.find('1111111111111110')
    if terminator_index != -1:
        binary_message = binary_message[:terminator_index]
        
    message = ""
    try:
        for i in range(0, len(binary_message), 8):
            byte = binary_message[i:i+8]
            if len(byte) == 8:
                message += chr(int(byte, 2))
    except ValueError:
        return "[TOOL ERROR] - Could not decode message. Invalid binary sequence."
    
    return message if message else "[TOOL INFO] - No hidden message found or could not be extracted."

def detect_steganography_presence(image_path):
    """
    Attempts to detect the presence of LSB steganography by analyzing LSB patterns.
    This is a very basic detection and can produce false positives/negatives.
    A more advanced detection would involve statistical analysis (e.g., RS Analysis, Chi-Square).
    For this basic implementation, we'll just check if the LSBs are highly random.
    """
    img = Image.open(image_path)
    if img.mode not in ['RGB', 'RGBA']:
        img = img.convert('RGB')

    lsb_values = []
    for pixel in img.getdata():
        for channel in pixel[:3]:
            lsb_values.append(channel & 1)

    # Basic randomness check: count consecutive identical LSBs
    # In a natural image, LSBs tend to be more random. In a stego image, they might have patterns.
    # This is a very crude heuristic.
    
    if not lsb_values:
        return "[TOOL INFO] - Image has no pixel data for analysis."

    consecutive_ones = 0
    consecutive_zeros = 0
    total_bits = len(lsb_values)

    for i in range(1, total_bits):
        if lsb_values[i] == lsb_values[i-1]:
            if lsb_values[i] == 1:
                consecutive_ones += 1
            else:
                consecutive_zeros += 1
    
    # Thresholds are arbitrary and would need fine-tuning with a dataset
    if (consecutive_ones + consecutive_zeros) / total_bits > 0.6: # If more than 60% are consecutive
        return "[TOOL WARNING] - High probability of LSB steganography detected (based on basic randomness check)."
    else:
        return "[TOOL INFO] - No obvious LSB steganography patterns detected (based on basic randomness check)."


def run(**args):
    """
    Main entry point for the Image Steganalysis tool.
    Actions: 'extract', 'detect'.
    Args:
        image_path (str): Path to the input image.
        action (str): 'extract' or 'detect'.
        output_path (str, optional): Path for the output file for extraction.
    """
    image_path = args.get('image_path')
    action = args.get('action')
    # message and output_path for hide action are no longer relevant here
    output_path = args.get('output_path')

    if not image_path:
        return "[TOOL ERROR] - Image path is required."
    if not action:
        return "[TOOL ERROR] - Action (extract, detect) is required."

    output_message = ""
    try:
        if action == 'extract':
            extracted_msg = extract_message(image_path)
            output_message = f"Extracted Message: {extracted_msg}"
            if output_path: # Save extracted message to a file if output_path is provided
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(extracted_msg)
                output_message += f"\nExtracted message saved to: {output_path}"

        elif action == 'detect':
            output_message = detect_steganography_presence(image_path)
        else:
            return "[TOOL ERROR] - Invalid action. Choose 'extract' or 'detect'."
        
    except Exception as e:
        return f"[TOOL ERROR] - An unexpected error occurred: {type(e).__name__} - {e}"

    # Generate Report
    root_dir = get_project_root()
    cases_dir = os.path.join(root_dir, "cases")
    if not os.path.exists(cases_dir):
        os.makedirs(cases_dir)
            
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    report_filename = f"{TOOL_NAME.replace(' ', '_')}_report_{timestamp}.html"
    report_path = os.path.join(cases_dir, report_filename)
    
    html_report_data = {
        "tool_name": TOOL_NAME,
        "action": action,
        "image_path": image_path,
        "output_path": output_path if action == 'extract' else "N/A",
        "result": output_message
    }
    
    # Convert data to a pretty JSON string for the report content
    report_content_str = json.dumps(html_report_data, indent=2)

    generated_report_path = generate_html_report(TOOL_NAME, report_content_str, report_path)

    final_output = output_message
    if generated_report_path:
        final_output += f"\nReport generated at: {generated_report_path}"
    else:
        final_output += "\nFailed to generate report."

    return final_output
