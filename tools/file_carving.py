# tools/file_carving.py
import os
import json
import datetime
import mmap
from core.utils import get_project_root
from core.reporting import generate_html_report
from core.case_manager import case_manager

TOOL_NAME = "File Carving"

# Define common file signatures (magic bytes)
# (Start Bytes, End Bytes, File Extension)
FILE_SIGNATURES = {
    "JPEG": (b'\xFF\xD8\xFF\xE0', b'\xFF\xD9', 'jpg'),
    "PNG": (b'\x89\x50\x4E\x47\x0D\x0A\x1A\x0A', b'\x49\x45\x4E\x44\xAE\x42\x60\x82', 'png'),
    "WAV": (b'RIFF', b'WAVE', 'wav'), # WAV files are more complex as 'WAVE' is internal, needs size checks
    # For simplicity, WAV carving here will look for RIFF at start and assume end with file size
}

def carve_files(disk_image_path, output_directory, file_type_to_carve=None):
    """
    Performs basic file carving on a disk image (or any binary file)
    by searching for known file headers and footers using memory-mapping to handle large files.
    """
    carved_files_info = []

    if not os.path.exists(disk_image_path):
        return "[TOOL ERROR] - Disk image path not found."
    if not os.path.isdir(output_directory):
        os.makedirs(output_directory, exist_ok=True)
    
    file_size = os.path.getsize(disk_image_path)
    if file_size == 0:
        return "Disk image is empty."

    target_signatures = {}
    if file_type_to_carve and file_type_to_carve.upper() in FILE_SIGNATURES:
        target_signatures[file_type_to_carve.upper()] = FILE_SIGNATURES[file_type_to_carve.upper()]
    else:
        target_signatures = FILE_SIGNATURES # Carve all known types

    with open(disk_image_path, 'rb') as f_image:
        # Use memory-mapping for efficient large file access
        with mmap.mmap(f_image.fileno(), 0, access=mmap.ACCESS_READ) as mm:
            offset = 0
            while offset < file_size:
                found = False
                for file_type, (start_sig, end_sig, ext) in target_signatures.items():
                    start_index = mm.find(start_sig, offset)
                    
                    if start_index != -1:
                        end_index = -1
                        carved_data = b''

                        # Special handling for WAV due to its structure
                        if file_type == "WAV":
                            # Check if 'WAVE' follows 'RIFF'
                            if start_index + 12 < file_size and mm[start_index+8:start_index+12] == b'WAVE':
                                # Read chunk size (4 bytes after RIFF header)
                                chunk_size_bytes = mm[start_index+4 : start_index+8]
                                # WAV chunk size is little-endian
                                chunk_size = int.from_bytes(chunk_size_bytes, byteorder='little') + 8
                                if chunk_size > 0:
                                    end_index = start_index + chunk_size
                                    end_index = min(end_index, file_size)
                        else:
                            end_index = mm.find(end_sig, start_index + len(start_sig))
                            if end_index != -1:
                                end_index += len(end_sig) # Include the footer

                        if end_index != -1 and end_index > start_index:
                            carved_file_name = f"carved_{file_type}_{datetime.datetime.now().strftime('%Y%m%d%H%M%S%f')}.{ext}"
                            carved_file_path = os.path.join(output_directory, carved_file_name)
                            
                            # Stream the data in chunks to avoid memory exhaustion
                            CHUNK_SIZE = 1024 * 1024 # 1MB chunks
                            with open(carved_file_path, 'wb') as f_carved:
                                current_pos = start_index
                                while current_pos < end_index:
                                    read_size = min(CHUNK_SIZE, end_index - current_pos)
                                    f_carved.write(mm[current_pos : current_pos + read_size])
                                    current_pos += read_size
                            
                            actual_end_offset = end_index
                            carved_files_info.append({
                                "file_type": file_type,
                                "start_offset": start_index,
                                "end_offset": actual_end_offset,
                                "size": end_index - start_index,
                                "output_path": carved_file_path
                            })
                            offset = actual_end_offset # Continue search after this carved file
                            found = True
                            break # Break from inner loop, continue from new offset

                if not found:
                    # Move to the next byte if no signature was found at the current offset
                    # A more optimized approach would be to jump to the next potential start offset,
                    # but this is safer for a basic implementation.
                    offset += 1
            
    return carved_files_info

def run(**kwargs):
    """
    Main entry point for the File Carving tool.
    Args:
        disk_image_path (str): Path to the disk image or binary file to carve.
        output_directory (str): Directory to save carved files.
        file_type_to_carve (str, optional): Specific file type to carve (e.g., 'JPEG', 'PNG', 'WAV').
                                            If None, all known types will be carved.
    """
    disk_image_path = kwargs.get('disk_image_path')
    output_directory = kwargs.get('output_directory')
    file_type_to_carve = kwargs.get('file_type_to_carve')

    if not disk_image_path or not output_directory:
        return "[TOOL ERROR] - disk_image_path and output_directory are required."

    output_message = ""
    carved_files = []
    try:
        carved_files = carve_files(disk_image_path, output_directory, file_type_to_carve)
        
        if carved_files and isinstance(carved_files, list):
            output_message = f"Successfully carved {len(carved_files)} files.\n"
            for f in carved_files:
                output_message += f"- Type: {f['file_type']}, Path: {f['output_path']}, Size: {f['size']} bytes, Offset: {f['start_offset']}\n"
        elif isinstance(carved_files, str): # Handle string return for errors/empty
            output_message = carved_files
        else:
            output_message = "No files of the specified types were found."
        
    except Exception as e:
        return f"[TOOL ERROR] - An unexpected error occurred: {type(e).__name__} - {e}"

    # --- Generate Case-Aware Report ---
    active_case_path = case_manager.get_active_case_path()
    if active_case_path:
        report_dir = active_case_path
    else:
        # Fallback to root cases directory if no case is active
        report_dir = os.path.join(get_project_root(), "cases")

    os.makedirs(report_dir, exist_ok=True)
            
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    report_filename = f"{TOOL_NAME.replace(' ', '_')}_report_{timestamp}.html"
    report_path = os.path.join(report_dir, report_filename)
    
    reportable_files = carved_files if isinstance(carved_files, list) else []
    
    html_report_data = {
        "tool_name": TOOL_NAME,
        "disk_image_path": disk_image_path,
        "output_directory": output_directory,
        "file_type_to_carve": file_type_to_carve if file_type_to_carve else "All Known Types",
        "carved_files_count": len(reportable_files),
        "carved_files": reportable_files,
        "result_summary": output_message
    }
    
    report_content_str = json.dumps(html_report_data, indent=2)

    generated_report_path = generate_html_report(TOOL_NAME, report_content_str, report_path)

    final_output = output_message
    if generated_report_path:
        log_message = f"Generated File Carving report: {os.path.basename(generated_report_path)}"
        final_output += f"\n{log_message}"
        case_manager.add_log(TOOL_NAME, log_message)
    else:
        final_output += "\nFailed to generate report."

    return final_output