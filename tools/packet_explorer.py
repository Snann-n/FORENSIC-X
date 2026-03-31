# tools/packet_explorer.py
from core.data_bus import data_bus

TOOL_NAME = "Packet Explorer"

def run(**kwargs):
    """
    Retrieves captured packets from the data bus and displays them.
    """
    captured_packets = data_bus.get_evidence("captured_packets")
    
    if not captured_packets:
        return "No packets found in the data bus. Run the 'Packet Sniffer' tool first."
        
    output = "Captured Packets from Data Bus:\n"
    output += "===============================\n\n"
    
    for i, packet_info in enumerate(captured_packets):
        output += f"--- Packet {i+1} ---\n"
        output += f"  Summary: {packet_info.get('summary', 'N/A')}\n"
        for layer in packet_info.get('layers', []):
            output += f"  Layer: {layer.get('layer', 'N/A')}\n"
            for key, value in layer.items():
                if key != 'layer':
                    output += f"    {key.capitalize()}: {value}\n"
        output += "\n"
        
    return output
