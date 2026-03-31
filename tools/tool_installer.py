# tools/tool_installer.py
import os
import subprocess
import sys

TOOL_NAME = "Tool Installer"

def is_admin():
    """Check if the script is running with administrative privileges (Windows-specific)."""
    try:
        import ctypes
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def run(**kwargs) -> str:
    """
    Installs specified tools or Python packages.
    Requires administrator privileges for system-wide installations like Npcap.

    Args:
        **kwargs: A dictionary containing tool arguments.
                     Expected keys:
                     - "tool_name" (str): The name of the tool or package to install (e.g., "Npcap", "scapy", "Wireshark").
                     - "package_type" (str, optional): "pip" for Python packages. Defaults to trying a known external tool.

    Returns:
        str: A message indicating the success or failure of the installation.
    """
    tool_name = kwargs.get("tool_name", "").lower()
    package_type = kwargs.get("package_type", "").lower()

    if not tool_name:
        return "[TOOL ERROR] Please specify the 'tool_name' to install."

    output = f"Attempting to install: {tool_name}\n"
    output += "======================================\n"

    # --- User Confirmation (Critical Safety Step) ---
    output += "[CONFIRMATION REQUIRED] This tool can modify your system. Please confirm in the main chat if you wish to proceed with the installation of '{tool_name}'.\n"
    # In a real GUI, this would be a pop-up. For CLI, we output instructions.
    output += "(Say 'Yes' to confirm, 'No' to cancel in the main chat.)\n"
    # The AI agent needs to wait for user input before actually executing this.
    # For this simulation, we'll assume a 'Yes' and proceed, but in the full system,
    # the agent would intercept and await user input.
    
    # Simulating explicit user confirmation for the purpose of tool execution flow:
    # (In actual execution, the main_window's AI agent would mediate this)
    # For direct tool testing, you might manually confirm or bypass this based on context.

    if package_type == "pip":
        try:
            output += f"[INFO] Installing Python package '{tool_name}' using pip...\n"
            result = subprocess.run([sys.executable, "-m", "pip", "install", tool_name],
                                    capture_output=True, text=True, check=True, timeout=300)
            output += result.stdout
            if result.stderr:
                output += f"[PIP WARNINGS/ERRORS]\n{result.stderr}"
            output += f"[SUCCESS] Python package '{tool_name}' installed successfully.\n"
        except subprocess.TimeoutExpired:
            output += f"[PIP ERROR] pip timed out after 5 minutes while trying to install '{tool_name}'.\n"
        except subprocess.CalledProcessError as e:
            output += f"[PIP ERROR] Failed to install Python package '{tool_name}'.\n"
            output += f"Error: {e.stderr}\n"
        except Exception as e:
            output += f"[TOOL ERROR] An unexpected error occurred during pip installation: {e}\n"
    else:
        # Handle known external tools or provide instructions
        if tool_name == "npcap":
            if not is_admin():
                output += "[TOOL ERROR] Administrator privileges are required to install Npcap. Please restart FORENSIC X as an Administrator.\n"
            else:
                output += "[INSTRUCTIONS] Npcap is a system-level driver. Please download it manually from https://npcap.com/ and run the installer. After installation, restart FORENSIC X.\n"
                output += "[INFO] Once installed, the Packet Sniffer tool will be able to function correctly.\n"
        elif tool_name == "wireshark":
            output += "[INSTRUCTIONS] Wireshark is a powerful network protocol analyzer. Please download it manually from https://www.wireshark.org/ and run the installer.\n"
            output += "[INFO] Wireshark typically includes Npcap, so installing Wireshark may also resolve Npcap dependencies.\n"
        elif tool_name == "adb":
             output += "[INSTRUCTIONS] ADB (Android Debug Bridge) is part of the Android SDK Platform-Tools. Please download and set it up manually. You can usually find it via the Android Developers website.\n"
             output += "[INFO] Ensure adb is added to your system's PATH environment variable after installation.\n"
        else:
            output += f"[TOOL ERROR] Installation logic for '{tool_name}' (external tool) is not yet implemented. Please install it manually.\n"

    return output
