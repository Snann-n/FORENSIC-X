# tools/packet_sniffer.py
import os
import ctypes
from scapy.all import sniff, IP, TCP, UDP
from scapy.arch.windows import get_windows_if_list
from core.data_bus import data_bus

TOOL_NAME = "Packet Sniffer"

def is_admin():
    """Check if the script is running with administrative privileges."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def get_network_interfaces() -> list:
    """Returns a list of available network interfaces for Scapy."""
    interfaces = []
    for iface in get_windows_if_list():
        interfaces.append(iface.get("description", iface.get("name", "Unknown Interface")))
    return interfaces

def run(**kwargs) -> str:
    """
    Captures network packets, publishes them to the data bus, and returns a summary.
    """
    if not is_admin():
        return "[TOOL ERROR] Administrator privileges are required to capture packets."

    available_interfaces = get_network_interfaces()
    if not available_interfaces:
        return "[TOOL ERROR] No active network interfaces found or Npcap is not installed."

    count = int(kwargs.get("count", 10))
    timeout = int(kwargs.get("timeout", 15))
    interface_name = kwargs.get("interface")
    bpf_filter = kwargs.get("bpf_filter", "")

    if interface_name and interface_name not in available_interfaces:
        return f"[TOOL ERROR] Interface '{interface_name}' not found. Available: {', '.join(available_interfaces)}"

    try:
        captured_packets_data = []
        
        def process_packet(packet):
            packet_info = {
                "summary": packet.summary(),
                "layers": []
            }
            if packet.haslayer(IP):
                ip_layer = {
                    "layer": "IP",
                    "src": packet[IP].src,
                    "dst": packet[IP].dst,
                    "proto": packet[IP].proto
                }
                packet_info["layers"].append(ip_layer)
                if packet.haslayer(TCP):
                    tcp_layer = {
                        "layer": "TCP",
                        "sport": packet[TCP].sport,
                        "dport": packet[TCP].dport,
                        "flags": str(packet[TCP].flags)
                    }
                    packet_info["layers"].append(tcp_layer)
                elif packet.haslayer(UDP):
                    udp_layer = {
                        "layer": "UDP",
                        "sport": packet[UDP].sport,
                        "dport": packet[UDP].dport
                    }
                    packet_info["layers"].append(udp_layer)
            
            captured_packets_data.append(packet_info)

        output = f"Starting packet capture (Count: {count}, Timeout: {timeout}s, Interface: {interface_name or 'Default'}, Filter: '{bpf_filter}')\n"
        output += "================================================================================\n"
        
        sniff(prn=process_packet, count=count, timeout=timeout, iface=interface_name, filter=bpf_filter)
        
        if not captured_packets_data:
            output += "No packets were captured."
            return output
            
        data_bus.add_evidence(TOOL_NAME, "captured_packets", captured_packets_data)
        
        for i, packet_info in enumerate(captured_packets_data):
            output += f"\n--- Packet {i+1} ---\n"
            output += f"Summary: {packet_info['summary']}\n"
            for layer in packet_info['layers']:
                for key, value in layer.items():
                    output += f"  {key.capitalize()}: {value}\n"
        
        return output
        
    except Exception as e:
        return f"[TOOL ERROR] An unexpected error occurred: {type(e).__name__} - {e}"

