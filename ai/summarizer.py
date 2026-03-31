# ai/summarizer.py
import re
from collections import Counter

class Summarizer:
    def summarize(self, tool_name: str, tool_output: str) -> str:
        """
        Summarizes the output of a tool.
        """
        if tool_name == "USB History":
            return self.summarize_usb_history(tool_output)
        elif tool_name == "Process Viewer":
            return self.summarize_process_list(tool_output)
        elif tool_name == "Event Logs":
            return self.summarize_event_logs(tool_output)
        elif tool_name == "Packet Sniffer":
            return self.summarize_packet_sniffer(tool_output)
        elif tool_name == "EXIF Tool":
            return self.summarize_exif_data(tool_output)
        elif tool_name == "File Metadata":
            return self.summarize_file_metadata(tool_output)
        elif tool_name == "Hex Viewer":
            return self.summarize_hex_view(tool_output)
        elif tool_name == "File Hash Generator":
            return self.summarize_file_hash(tool_output)
        elif tool_name == "Screen Capture":
            return self.summarize_screen_capture(tool_output)
        elif tool_name == "OCR Tool":
            return self.summarize_ocr(tool_output)
        else:
            # Default summarizer: return the first 10 lines
            return "\n".join(tool_output.splitlines()[:10])

    def summarize_usb_history(self, tool_output: str) -> str:
        """
        Summarizes the output of the USB History tool.
        """
        lines = tool_output.strip().split('\n')
        devices = [line for line in lines if "Friendly Name" in line]
        
        if not devices:
            return "No USB devices with friendly names found in the history."
            
        summary = f"Found {len(devices)} USB devices with friendly names:\n"
        for device in devices:
            summary += f"- {device.split(':', 1)[1].strip()}\n"
            
        return summary

    def summarize_process_list(self, tool_output: str) -> str:
        """
        Summarizes the output of the Process Viewer tool.
        """
        lines = tool_output.strip().split('\n')
        if len(lines) <= 3:
            return "No process information to summarize."

        process_lines = lines[3:]
        total_processes = len(process_lines)
        
        process_names = [line.split()[1] for line in process_lines if len(line.split()) > 1]
        
        summary = f"Found {total_processes} running processes.\n"
        
        if process_names:
            summary += "\nMost common processes:\n"
            name_counts = Counter(process_names)
            for name, count in name_counts.most_common(5):
                summary += f"- {name}: {count} instances\n"
                
        return summary

    def summarize_event_logs(self, tool_output: str) -> str:
        """
        Summarizes the output of the Event Logs tool.
        """
        if not tool_output.strip():
            return "No event logs to summarize."

        event_ids = re.findall(r"Event ID:\s*(\d+)", tool_output)
        
        if not event_ids:
            return "Could not find any Event IDs in the log output."

        summary = f"Analyzed {len(event_ids)} event log entries.\n"
        summary += "\nEvent ID distribution:\n"
        
        id_counts = Counter(event_ids)
        for event_id, count in id_counts.most_common():
            summary += f"- Event ID {event_id}: {count} times\n"
            
        return summary
        
    def summarize_packet_sniffer(self, tool_output: str) -> str:
        """
        Summarizes the output of the Packet Sniffer tool.
        """
        lines = tool_output.strip().split('\n')
        packets = [line for line in lines if "--- Packet" in line]
        
        if not packets:
            return "No packets to summarize."
            
        summary = f"Captured {len(packets)} packets.\n"
        
        # Extract protocol types from the summary lines
        protocols = []
        for line in lines:
            if "--- Packet" not in line and line.strip():
                parts = line.split('/')
                # This is a very basic way to get the top-level protocol
                # In a real scenario, you'd parse the scapy summary line more robustly
                if len(parts) > 1:
                    protocol = parts[0].strip().split()[-1] 
                    protocols.append(protocol)

        if protocols:
            summary += "\nProtocol distribution:\n"
            protocol_counts = Counter(protocols)
            for protocol, count in protocol_counts.most_common():
                summary += f"- {protocol}: {count} packets\n"
                
        return summary

    def summarize_exif_data(self, tool_output: str) -> str:
        """
        Summarizes the output of the EXIF Tool.
        """
        if "No EXIF metadata found" in tool_output:
            return "No EXIF data to summarize."

        summary = "Key EXIF Data:\n"
        important_tags = ["Make", "Model", "DateTimeOriginal", "GPSInfo"]
        
        lines = tool_output.strip().split('\n')
        
        found_tags = 0
        for line in lines:
            for tag in important_tags:
                if line.startswith(tag):
                    summary += f"- {line}\n"
                    found_tags += 1
        
        if found_tags == 0:
            return "No key EXIF tags (Make, Model, DateTimeOriginal, GPSInfo) were found."
            
        return summary

    def summarize_file_metadata(self, tool_output: str) -> str:
        """
        Summarizes the output of the File Metadata tool.
        The output is already a summary, so we just return it.
        """
        return tool_output

    def summarize_hex_view(self, tool_output: str) -> str:
        """
        Summarizes the output of the Hex Viewer tool.
        Returns the first 15 lines of the hex dump.
        """
        return "\n".join(tool_output.splitlines()[:15])

    def summarize_file_hash(self, tool_output: str) -> str:
        """
        Summarizes the output of the File Hash Generator tool.
        The output is already a summary, so we just return it.
        """
        return tool_output

    def summarize_screen_capture(self, tool_output: str) -> str:
        """
        Summarizes the output of the Screen Capture tool.
        The output is already a summary, so we just return it.
        """
        return tool_output
        
    def summarize_ocr(self, tool_output: str) -> str:
        """
        Summarizes the output of the OCR tool.
        Returns the first 15 lines of the extracted text.
        """
        return "\n".join(tool_output.splitlines()[:15])