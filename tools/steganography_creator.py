# tools/steganography_creator.py
import os
import json
import datetime
from PIL import Image
from scipy.io.wavfile import read, write
import numpy as np
from core.utils import get_project_root
from core.reporting import generate_html_report

TOOL_NAME = "Steganography Creator"

def hide_message_in_image(image_path, message, output_path):
    """
    Hides a message within an image using LSB steganography.
    """
    try:
        img = Image.open(image_path)
    except FileNotFoundError:
        return "[TOOL ERROR] - Image file not found."
    except Exception as e:
        return f"[TOOL ERROR] - Could not open image: {e}"

    if img.mode not in ['RGB', 'RGBA']:
        img = img.convert('RGB')
    
    width, height = img.size
    binary_message = ''.join(format(ord(char), '08b') for char in message) + '1111111111111110' # Terminator
    
    if len(binary_message) > width * height * 3: # 3 channels for RGB
        return "[TOOL ERROR] - Message too long to hide in the image."

    data_index = 0
    img_data = list(img.getdata())

    for i in range(len(img_data)):
        pixel = list(img_data[i])
        for j in range(3): # Iterate over R, G, B channels
            if data_index < len(binary_message):
                pixel[j] = pixel[j] & ~1 | int(binary_message[data_index])
                data_index += 1
        img_data[i] = tuple(pixel)
        if data_index >= len(binary_message):
            break

    try:
        img.putdata(img_data)
        img.save(output_path)
    except Exception as e:
        return f"[TOOL ERROR] - Could not save output image: {e}"

    return f"Message hidden successfully in {output_path}"

def hide_message_in_audio(audio_path, message, output_path):
    """
    Hides a message within a WAV audio file using LSB steganography.
    """
    try:
        samplerate, data = read(audio_path)
    except FileNotFoundError:
        return "[TOOL ERROR] - Audio file not found."
    except ValueError:
        return "[TOOL ERROR] - Invalid WAV file format or not a mono WAV file."

    if data.ndim > 1:
        data = data[:, 0]

    binary_message = ''.join(format(ord(char), '08b') for char in message) + '1111111111111110' # Terminator
    
    if data.dtype not in [np.int16, np.int32]:
        return f"[TOOL ERROR] - Audio data type {data.dtype} not supported for LSB steganography. Expected int16 or int32."

    if len(binary_message) > data.size:
        return "[TOOL ERROR] - Message too long to hide in the audio file."

    stego_data = data.copy()
    data_index = 0

    for i in range(stego_data.size):
        if data_index < len(binary_message):
            stego_data[i] = (stego_data[i] & ~1) | int(binary_message[data_index])
            data_index += 1
        else:
            break
            
    try:
        write(output_path, samplerate, stego_data.astype(data.dtype))
    except Exception as e:
        return f"[TOOL ERROR] - Could not save output audio file: {e}"

    return f"Message hidden successfully in {output_path}"

def run(**kwargs):
    """
    Main entry point for the Steganography Creator tool.
    Action: 'hide'.
    Args:
        media_type (str): 'image' or 'audio'.
        input_path (str): Path to the input media file.
        message (str): Message to hide.
        output_path (str): Path for the output stego media file.
    """
    media_type = kwargs.get('media_type')
    input_path = kwargs.get('input_path')
    message = kwargs.get('message')
    output_path = kwargs.get('output_path')

    if not media_type or not input_path or not message or not output_path:
        return "[TOOL ERROR] - media_type, input_path, message, and output_path are all required."

    output_message = ""
    try:
        if media_type == 'image':
            output_message = hide_message_in_image(input_path, message, output_path)
        elif media_type == 'audio':
            if not input_path.lower().endswith('.wav'):
                return "[TOOL ERROR] - Only WAV audio files are currently supported for hiding messages."
            output_message = hide_message_in_audio(input_path, message, output_path)
        else:
            return "[TOOL ERROR] - Invalid media_type. Choose 'image' or 'audio'."
        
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
        "media_type": media_type,
        "input_path": input_path,
        "message_length": len(message),
        "output_path": output_path,
        "result": output_message
    }
    
    report_content_str = json.dumps(html_report_data, indent=2)

    generated_report_path = generate_html_report(TOOL_NAME, report_content_str, report_path)

    final_output = output_message
    if generated_report_path:
        final_output += "\nReport generated at: {generated_report_path}"
    else:
        final_output += "\nFailed to generate report."

    return final_output
