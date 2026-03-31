# tools/usb_history.py
import winreg
import os
import datetime
import ctypes
from core.reporting import generate_html_report
from core.utils import get_project_root, is_admin
from core.data_bus import data_bus
from core.case_manager import case_manager

TOOL_NAME = "USB History"

def _get_usb_devices_from_registry():
    """
    Queries the Windows Registry for USB device history.
    Returns a list of dictionaries, each representing a USB device.
    May raise PermissionError if not run as admin.
    """
    devices = []
    try:
        registry_key = r"SYSTEM\CurrentControlSet\Enum\USBSTOR"
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, registry_key)
        
        for i in range(winreg.QueryInfoKey(key)[0]):
            try:
                subkey_name = winreg.EnumKey(key, i)
                device_info = {"device": subkey_name, "instances": []}
                
                subkey = winreg.OpenKey(key, subkey_name)
                for j in range(winreg.QueryInfoKey(subkey)[0]):
                    instance_name = winreg.EnumKey(subkey, j)
                    instance_key = winreg.OpenKey(subkey, instance_name)
                    
                    try:
                        friendly_name, _ = winreg.QueryValueEx(instance_key, "FriendlyName")
                        device_info["instances"].append({"instance": instance_name, "friendly_name": friendly_name})
                    except FileNotFoundError:
                        pass # Not all devices have a friendly name
                        
                    winreg.CloseKey(instance_key)
                
                devices.append(device_info)
                
            except Exception as e:
                # Log or handle errors for individual subkeys, but don't stop the whole process
                print(f"  - Error reading subkey: {e}\n")
            finally:
                if 'subkey' in locals():
                    winreg.CloseKey(subkey)
        
        winreg.CloseKey(key)
        return devices

    except FileNotFoundError:
        # Return a string to indicate the key was not found, which is a specific, non-permission error state.
        return "USBSTOR key not found. No USB history available."
    except Exception as e:
        # Catch other potential exceptions during registry access.
        return f"[TOOL ERROR] An unexpected error occurred during registry access: {type(e).__name__} - {e}"

def run(**kwargs):
    """
    Queries the Windows Registry for USB device history, generates an HTML report
    into the active case folder, and publishes the findings to the data bus.
    This tool requires administrator privileges to run.
    """
    if not is_admin():
        return "[TOOL ERROR] Administrator privileges are required. Please run FORENSIC X as an administrator."

    output = ""
    try:
        devices = _get_usb_devices_from_registry()
    except PermissionError:
        # This is now the primary catch for permission issues if the is_admin check is somehow bypassed.
        return "[TOOL ERROR] Permission denied. Administrator privileges are required to access the USB history registry key."

    if isinstance(devices, str):
        return devices

    if not devices:
        return "No USB device history found."

    output += "USB Device History:\n"
    output += "===================\n"
    for device in devices:
        output += f"\nDevice: {device['device']}\n"
        for instance in device['instances']:
            output += f"  - Friendly Name: {instance['friendly_name']} (Instance: {instance['instance']})\n"

    data_bus.add_evidence(TOOL_NAME, "usb_devices", devices)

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
    
    generated_report_path = generate_html_report(TOOL_NAME, output, report_path)
    if generated_report_path:
        log_message = f"Generated USB History report: {os.path.basename(generated_report_path)}"
        output += f"\n{log_message}"
        # Add log to case metadata
        case_manager.add_log(TOOL_NAME, log_message)
    else:
        output += "\nFailed to generate report."

    return output
