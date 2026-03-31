import subprocess
import os

TOOL_NAME = "SHA1 Hash"

def run(**kwargs) -> str:
    """
    Calculates the SHA1 hash of a specified file using Windows' certutil.

    Args:
        **kwargs: A dictionary containing 'file_path'.

    Returns:
        str: The SHA1 hash of the file, or an error message.
    """
    file_path = kwargs.get("file_path")

    if not file_path:
        return "[TOOL ERROR] SHA1 Hash - Missing 'file_path' argument."

    if not os.path.exists(file_path):
        return f"[TOOL ERROR] SHA1 Hash - File not found: {file_path}"

    try:
        # Use certutil to calculate SHA1 hash
        # Example output:
        # SHA1 hash of file C:\test.txt:
        # a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8g9h0
        # CertUtil: -hashfile command completed successfully.
        command = ["certutil", "-hashfile", file_path, "SHA1"]
        process = subprocess.run(command, capture_output=True, text=True, check=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=120)
        
        output_lines = process.stdout.splitlines()
        for line in output_lines:
            if "SHA1 hash of file" in line:
                continue
            if "CertUtil:" in line:
                continue
            # The hash is typically the line between the "SHA1 hash of file" and "CertUtil:" lines
            if line.strip():
                return line.strip()
        return "[TOOL ERROR] SHA1 Hash - Could not parse hash from certutil output."

    except FileNotFoundError:
        return "[TOOL ERROR] SHA1 Hash - 'certutil.exe' not found. This tool is for Windows only."
    except subprocess.TimeoutExpired:
        return "[TOOL ERROR] SHA1 Hash - certutil timed out after 120 seconds. The file may be too large."
    except subprocess.CalledProcessError as e:
        return f"[TOOL ERROR] SHA1 Hash - certutil failed: {e.stderr}"
    except Exception as e:
        return f"[TOOL ERROR] SHA1 Hash - An unexpected error occurred: {e}"
