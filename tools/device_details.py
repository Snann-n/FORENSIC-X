# tools/device_details.py
from core.data_bus import data_bus

TOOL_NAME = "Device Details"

def run(**kwargs):
    """
    Retrieves USB device details from the data bus and displays them.
    """
    usb_devices = data_bus.get_evidence("usb_devices")
    
    if not usb_devices:
        return "No USB device details found in the data bus. Run the 'USB History' tool first."
        
    output = "USB Device Details from Data Bus:\n"
    output += "===================================\n\n"
    
    for device in usb_devices:
        output += f"Device: {device.get('device', 'N/A')}\n"
        for instance in device.get('instances', []):
            output += f"  - Instance: {instance.get('instance', 'N/A')}\n"
            output += f"    - Friendly Name: {instance.get('friendly_name', 'N/A')}\n"
        output += "\n"
        
    return output
