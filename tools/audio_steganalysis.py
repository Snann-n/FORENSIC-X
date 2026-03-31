# tools/audio_steganalysis.py
import os
import json
import datetime
from scipy.io.wavfile import read, write
import numpy as np
from core.utils import get_project_root
from core.reporting import generate_html_report

TOOL_NAME = "Audio Steganalysis"



def extract_message_audio(audio_path):
    """
    Extracts a hidden message from a WAV audio file using LSB steganography.
    """
    try:
        samplerate, data = read(audio_path)
    except FileNotFoundError:
        return "[TOOL ERROR] - Audio file not found."
    except ValueError:
        return "[TOOL ERROR] - Invalid WAV file format or not a mono WAV file."

    if data.ndim > 1:
        data = data[:, 0]

    binary_message = ""
    for sample in data:
        binary_message += str(sample & 1)

    # Search for terminator
    terminator_index = binary_message.find('1111111111111110')
    if terminator_index != -1:
        binary_message = binary_message[:terminator_index]
    else:
        return "[TOOL INFO] - No terminator found or message is incomplete."
        
    message = ""
    try:
        for i in range(0, len(binary_message), 8):
            byte = binary_message[i:i+8]
            if len(byte) == 8:
                message += chr(int(byte, 2))
    except ValueError:
        return "[TOOL ERROR] - Could not decode message. Invalid binary sequence."
    
    return message if message else "[TOOL INFO] - No hidden message found or could not be extracted."

def detect_steganography_audio_presence(audio_path):
    """
    Attempts to detect the presence of LSB steganography in a WAV audio file.
    This is a very basic detection and can produce false positives/negatives.
    It checks for unusual patterns in LSBs, like an unusually low variance or high correlation,
    which might indicate embedded data.
    """
    try:
        samplerate, data = read(audio_path)
    except FileNotFoundError:
        return "[TOOL ERROR] - Audio file not found."
    except ValueError:
        return "[TOOL ERROR] - Invalid WAV file format or not a mono WAV file."

    if data.ndim > 1:
        data = data[:, 0]
        
    if data.size == 0:
        return "[TOOL INFO] - Audio file has no sample data for analysis."

    lsb_values = (data & 1).astype(np.int8)

    # Basic statistical test: randomness of LSBs
    # In natural audio, LSBs tend to be somewhat random.
    # If a message is hidden, LSBs might become more structured or less random.
    # One simple check is to compare the frequency of 0s and 1s.
    unique, counts = np.unique(lsb_values, return_counts=True)
    lsb_counts = dict(zip(unique, counts))

    count_zeros = lsb_counts.get(0, 0)
    count_ones = lsb_counts.get(1, 0)
    
    total_lsbs = count_zeros + count_ones

    if total_lsbs == 0:
        return "[TOOL INFO] - No LSB data to analyze."

    # A perfectly random bit stream would have 50% 0s and 50% 1s.
    # Significant deviation might indicate embedded data.
    proportion_ones = count_ones / total_lsbs
    
    # Threshold for deviation from 0.5 (50%) - arbitrary for a basic check
    if abs(proportion_ones - 0.5) > 0.10: # If proportion deviates by more than 10%
        return "[TOOL WARNING] - Potential LSB steganography detected (unusual 0/1 LSB distribution)."
    else:
        return "[TOOL INFO] - No obvious LSB steganography patterns detected (0/1 LSB distribution appears normal)."


def run(**kwargs):
    """
    Main entry point for the Audio Steganalysis tool.
    Actions: 'extract', or 'detect'.
    Args:
        audio_path (str): Path to the input WAV audio file.
        action (str): 'extract' or 'detect'.
        output_path (str, optional): Path for the output audio file/extracted message file.
    """
    audio_path = kwargs.get('audio_path')
    action = kwargs.get('action')
    # message for hide action is no longer relevant here
    output_path = kwargs.get('output_path')

    if not audio_path:
        return "[TOOL ERROR] - Audio path is required."
    if not action:
        return "[TOOL ERROR] - Action (extract, detect) is required."
    if not audio_path.lower().endswith('.wav'):
        return "[TOOL ERROR] - Only WAV audio files are currently supported."

    output_message = ""
    try:
        if action == 'extract':
            extracted_msg = extract_message_audio(audio_path)
            output_message = f"Extracted Message: {extracted_msg}"
            if output_path: # Save extracted message to a file if output_path is provided
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(extracted_msg)
                output_message += f"\nExtracted message saved to: {output_path}"

        elif action == 'detect':
            output_message = detect_steganography_audio_presence(audio_path)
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
        "audio_path": audio_path,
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
