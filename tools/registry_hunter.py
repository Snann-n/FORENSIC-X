# tools/registry_hunter.py
import winreg
from core.data_bus import data_bus
from core.utils import is_admin

TOOL_NAME = "Registry Hunter"

def query_run_keys():
    """Queries common Run keys for startup programs and returns a list of dictionaries."""
    run_key_data = []
    output = "--- Startup Programs (Run Keys) ---\n"
    
    run_keys = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\RunOnce"),
    ]
    
    for hive, key_path in run_keys:
        try:
            key = winreg.OpenKey(hive, key_path, 0, winreg.KEY_READ)
            output += f"\n[+] Found Key: {key_path}\n"
            
            i = 0
            while True:
                try:
                    value_name, value_data, _ = winreg.EnumValue(key, i)
                    run_key_data.append({"key_path": key_path, "value_name": value_name, "value_data": value_data})
                    output += f"    - {value_name}: {value_data}\n"
                    i += 1
                except OSError:
                    break # No more values
            winreg.CloseKey(key)
        except FileNotFoundError:
            output += f"\n[-] Key not found: {key_path}\n"
        except Exception as e:
            output += f"\n[!] Error reading key {key_path}: {e}\n"
            
    return output, run_key_data

def query_recent_docs():
    """Queries the Most Recently Used (MRU) list for documents and returns a list of dictionaries."""
    recent_docs_data = []
    output = "\n--- Recently Opened Documents (MRU) ---\n"
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\RecentDocs"
    
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ)
        output += f"\n[+] Found Key: {key_path}\n"
        
        i = 0
        while True:
            try:
                value_name, value_data, _ = winreg.EnumValue(key, i)
                # The data is often a byte string, so we need to decode it
                if isinstance(value_data, bytes):
                    value_data = value_data.decode('utf-16-le', errors='ignore').rstrip('\x00')
                recent_docs_data.append({"key_path": key_path, "value_name": value_name, "value_data": value_data})
                output += f"    - {value_name}: {value_data}\n"
                i += 1
            except OSError:
                break # No more values
        winreg.CloseKey(key)
    except FileNotFoundError:
        output += f"\n[-] Key not found: {key_path}\n"
    except Exception as e:
        output += f"\n[!] Error reading key {key_path}: {e}\n"
        
    return output, recent_docs_data

def run(**kwargs):
    """
    Scans the Windows Registry for common forensic artifacts and publishes them to the data bus.
    """
    if not is_admin():
        return "[TOOL ERROR] Administrator privileges are required for a full registry scan (specifically for HKLM keys)."

    output = "Registry Hunter Tool\n"
    output += "====================\n\n"
    
    run_keys_output, run_key_data = query_run_keys()
    output += run_keys_output
    
    output += "\n" + "="*40 + "\n"
    
    recent_docs_output, recent_docs_data = query_recent_docs()
    output += recent_docs_output
    
    # Publish to data bus
    if run_key_data:
        data_bus.add_evidence(TOOL_NAME, "run_keys", run_key_data)
    if recent_docs_data:
        data_bus.add_evidence(TOOL_NAME, "recent_docs", recent_docs_data)
    
    return output
