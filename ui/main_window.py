# ui/main_window.py — FORSENSIC-X main interface (Tier-4 base)
import os
import ast
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTextEdit, QListWidget, QListWidgetItem,
    QLineEdit, QFrame, QSplitter, QInputDialog, QScrollArea, QTabWidget, 
    QAbstractItemView, QDockWidget, QComboBox, QFileDialog, QMessageBox 
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QObject, QTimer
from PyQt6.QtGui import QFont, QIcon
import winreg
import subprocess
import json
import logging
from typing import Optional # Added Optional

# AI agent
from ai.agent import Agent
from ai.summarizer import Summarizer
from ai.memory_manager import MemoryManager 

# Core Components
from core.ai_personas import PERSONAS_CONFIG # Use PERSONAS_CONFIG
from core.sift_connector import sift_connector
from ai.conference.conference_manager import ConferenceManager # Changed from core.conference_room to ai.conference.conference_manager

# Voice engine
from voice.voice_engine import speak, listen
from voice.wake_word import WakeWordDetector

# UI Components
from ui.jarvis_animation import JarvisCircle, AnimationState
from ui.base_tool_window import BaseToolWindow
from ui.tool_launcher_window import AdvancedToolLauncherWindow
from ui.timeline_window import TimelineWindow
from ui.case_window import CaseWindow
from ui.file_preview_window import FilePreviewWindow
from ui.command_center_window import CommandCenterWindow
from ui.conference_room_window import ConferenceRoomWindow
from ui.window_manager import WindowManager

# Specialized Conference Agents
from ai.conference.agents.commander import CommanderAgent
from ai.conference.agents.analyst import AnalystAgent
from ai.conference.agents.technician import TechnicianAgent
from ai.conference.agents.threat_intel import ThreatIntelligenceAgent
from ai.conference.agents.legal import LegalComplianceAgent


# Tool-specific Windows (for custom UIs)
from ui.sigcheck_window import SigcheckWindow
from ui.strings_window import StringsWindow
from ui.sleuthkit_window import SleuthkitWindow
from ui.volatility_window import VolatilityWindow
from ui.reg_ripper_window import RegRipperWindow
from ui.plaso_window import PlasoWindow
from ui.bulk_extractor_window import BulkExtractorWindow
from ui.mobile_forensics_window import MobileForensicsWindow
from ui.log_correlation_window import LogCorrelationWindow
from ui.cuckoo_window import CuckooWindow
from ui.remnux_window import RemnuxWindow
from ui.dev_hub_window import DevHubWindow

# System Monitors
from monitor.registry_monitor import RegistryMonitor
from monitor.filesystem_monitor import FileSystemMonitor
from tools.packet_sniffer import get_network_interfaces

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s')


# -----------------------------
# Worker Threads
# -----------------------------
class VoiceWorker(QObject): 
    finished=pyqtSignal(str)
    def run(self):
        try:
            text = listen()
            if not text: text = ""
            self.finished.emit(text)
        except Exception as e:
            logging.error("Error in VoiceWorker: %s", e)
            self.finished.emit("")

class WakeWordWorker(QObject): 
    wake_word_detected=pyqtSignal()
    finished = pyqtSignal()
    def __init__(self, detector):
        super().__init__()
        self.detector = detector
    def run(self):
        logging.debug("WakeWordWorker running.")
        self.detector.start()
        while self.detector.is_listening(): QThread.msleep(100)
        self.finished.emit()
    def handle_wake_word_callback(self):
        logging.debug("Wake word detected in callback, emitting signal.")
        self.wake_word_detected.emit()

class AIWorker(QThread): 
    finished = pyqtSignal(dict) # Changed to emit a dictionary
    def __init__(self, prompt, agent, parent=None):
        super().__init__(parent)
        self.prompt = prompt
        self.agent = agent
    def run(self):
        try:
            logging.info("AIWorker started.")
            result = self.agent.ask(self.prompt)
            logging.info(f"AIWorker received result: {result}")
            self.finished.emit(result)
        except Exception as e:
            logging.exception("Error in AIWorker:")
            error_response = {"type": "reply", "data": f"[AI ERROR] An unexpected error occurred: {e}"}
            self.finished.emit(error_response)

class ToolRunnerWorker(QThread): 
    result_ready=pyqtSignal(str,str)
    def __init__(self, tool_name, tool_fn, args=None, parent=None):
        super().__init__(parent)
        self.tool_name = tool_name
        self.tool_fn = tool_fn
        self.args = args or {}
    def run(self):
        logging.debug(f"ToolRunnerWorker started for {self.tool_name}")
        try:
            result = self.tool_fn(**self.args) # Unpack args dictionary into keyword arguments
            self.result_ready.emit(self.tool_name, str(result))
        except Exception as e:
            error_msg = f"[TOOL ERROR] {type(e).__name__} - {e}"
            logging.exception(f"Tool {self.tool_name} raised exception:")
            self.result_ready.emit(self.tool_name, error_msg)

class SpeakWorker(QThread): 
    started=pyqtSignal()
    finished=pyqtSignal()
    def __init__(self, text, speed_multiplier, parent=None): 
        super().__init__(parent)
        self.text = text
        self.speed_multiplier = speed_multiplier
    def run(self):
        self.started.emit()
        try: speak(self.text, speed_multiplier=self.speed_multiplier)
        except Exception as e:
            logging.error("Error in SpeakWorker: %s", e)
        finally: self.finished.emit()


# -----------------------------
# Main Window Class
# -----------------------------
class MainWindow(QMainWindow):
    TOOL_CONFIGS = {
        "System Forensics": {
            "Process Explorer": {"type": "sysinternals_gui", "tool_exe": "procexp.exe", "description": "Advanced task manager for Windows processes.", "tags": ["windows", "sysinternals", "process"]},
            "Process Monitor": {"type": "sysinternals_gui", "tool_exe": "procmon.exe", "description": "Real-time file system, Registry, and process/thread activity monitor.", "tags": ["windows", "sysinternals", "monitor", "filesystem", "registry"]},
            "Autoruns": {"type": "sysinternals_gui", "tool_exe": "autoruns.exe", "description": "Displays all configured auto-starting applications, services, and drivers.", "tags": ["windows", "sysinternals", "startup", "persistence"]},
            "TCPView": {"type": "sysinternals_gui", "tool_exe": "tcpview.exe", "description": "Command-line utility to show active TCP/UDP connections and ports.", "tags": ["windows", "sysinternals", "network", "connections"]},
            "Registry Hunter": {"type": "generic_tool", "tool_name": "Registry Hunter", "description": "Scans common Windows Registry keys for persistence mechanisms and recent activity.", "tags": ["windows", "registry", "persistence"]},
            "USB History": {"type": "generic_tool", "tool_name": "USB History", "description": "Extracts and analyzes USB device connection history from the system registry.", "tags": ["windows", "usb", "history"]},
            "Event Logs": {"type": "generic_tool", "tool_name": "Event Logs", "description": "Parses and displays Windows Event Logs.", "tags": ["windows", "logs", "events"]},

            "Event Log Explorer": {"type": "generic_tool", "tool_name": "Event Log Explorer", "prompts": [
                {"title": "Filter Event Logs", "label": "Enter filter key (e.g., Event ID, Source):", "key": "filter_key", "type": "text", "optional": True},
                {"title": "Filter Event Logs", "label": "Enter value for {filter_key}:", "key": "filter_value", "type": "text", "depends_on": "filter_key", "optional": True}
            ], "description": "Parses and filters Windows Event Logs (EVTX).", "tags": ["windows", "logs", "evtx", "security"]},
            "PowerShell Process Inspector": {"type": "generic_tool", "tool_name": "PowerShell Process Inspector", "prompts": [
                {"title": "Inspect Process", "label": "Enter Process ID (optional):", "key": "process_id", "type": "text", "optional": True}
            ], "description": "Provides a detailed listing of running processes using a PowerShell script.", "tags": ["windows", "process", "powershell", "inspector"]},
        },
        "File System Analysis": {
            "EXIF Tool": {"type": "generic_tool", "tool_name": "EXIF Tool", "prompts": [{"title": "Input for EXIF Tool", "label": "Enter file path:", "key": "file_path", "type": "text"}], "description": "Extracts EXIF metadata from image and other files.", "tags": ["metadata", "images", "exif"]},
            "File Metadata": {"type": "generic_tool", "tool_name": "File Metadata", "prompts": [{"title": "Input for File Metadata", "label": "Enter file path:", "key": "file_path", "type": "text"}], "description": "Extracts general file metadata.", "tags": ["metadata", "filesystem"]},
            "Hex Viewer": {"type": "generic_tool", "tool_name": "Hex Viewer", "prompts": [{"title": "Input for Hex Viewer", "label": "Enter file path:", "key": "file_path", "type": "text"}], "description": "Displays file content in hexadecimal format.", "tags": ["binary", "viewer"]},
            "File Hash Generator": {"type": "generic_tool", "tool_name": "File Hash Generator", "prompts": [{"title": "Input for File Hash Generator", "label": "Enter file path:", "key": "file_path", "type": "text"}], "description": "Generates cryptographic hashes of files (e.g., SHA256).", "tags": ["hashing", "integrity", "verification"]},
            "OCR Tool": {"type": "generic_tool", "tool_name": "OCR Tool", "prompts": [{"title": "Input for OCR Tool", "label": "Enter file path:", "key": "file_path", "type": "text"}], "description": "Extracts text from images using Optical Character Recognition.", "tags": ["ocr", "images", "text"]},
            "MD5 Hash": {"type": "generic_tool", "tool_name": "MD5 Hash", "prompts": [{"title": "Input for MD5 Hash", "label": "Enter file path:", "key": "file_path", "type": "text"}], "description": "Calculates the MD5 hash of a file.", "tags": ["hashing", "integrity", "verification"]},
            "SHA1 Hash": {"type": "generic_tool", "tool_name": "SHA1 Hash", "prompts": [{"title": "Input for SHA1 Hash", "label": "Enter file path:", "key": "file_path", "type": "text"}], "description": "Calculates the SHA1 hash of a file.", "tags": ["hashing", "integrity", "verification"]},
            "Go File Hasher": {"type": "generic_tool", "tool_name": "Go File Hasher", "prompts": [{"title": "Input for Go File Hasher", "label": "Enter file path:", "key": "file_path", "type": "text"}], "description": "Calculates MD5, SHA1, and SHA256 hashes of a file using a high-performance Go executable.", "tags": ["hashing", "integrity", "verification", "go"]},
            "C++ File Content Searcher": {"type": "generic_tool", "tool_name": "C++ File Content Searcher", "prompts": [
                {"title": "File to Search", "label": "Enter the full path to the file:", "key": "file_path", "type": "text"},
                {"title": "Text to Find", "label": "Enter the ASCII text string to search for:", "key": "search_string", "type": "text"}
            ], "description": "Searches a file for a given text string using a high-performance C++ executable.", "tags": ["file search", "string search", "cpp", "binary"]},
        },
        "Steganography": {
            "Image Steganalysis": {"type": "generic_tool", "tool_name": "Image Steganalysis", "prompts": [
                {"title": "Image Steganalysis", "label": "Image Path:", "key": "image_path", "type": "text"},
                {"title": "Image Steganalysis", "label": "Action (hide, extract, detect):", "key": "action", "type": "text"},
                {"title": "Image Steganalysis", "label": "Message (for 'hide' action):", "key": "message", "type": "text", "optional": True},
                {"title": "Image Steganalysis", "label": "Output Path (for 'hide'/'extract'):", "key": "output_path", "type": "text", "optional": True}
            ], "description": "Detects, extracts, or hides data in images using LSB.", "tags": ["steganography", "image", "lsb", "forensics"]},
            "Audio Steganalysis": {"type": "generic_tool", "tool_name": "Audio Steganalysis", "prompts": [
                {"title": "Audio Steganalysis", "label": "Audio Path (WAV):", "key": "audio_path", "type": "text"},
                {"title": "Audio Steganalysis", "label": "Action (hide, extract, detect):", "key": "action", "type": "text"},
                {"title": "Audio Steganalysis", "label": "Message (for 'hide' action):", "key": "message", "type": "text", "optional": True},
                {"title": "Audio Steganalysis", "label": "Output Path (for 'hide'/'extract'):", "key": "output_path", "type": "text", "optional": True}
            ], "description": "Detects, extracts, or hides data in WAV audio files using LSB.", "tags": ["steganography", "audio", "lsb", "forensics"]},
            "Steganography Creator": {"type": "generic_tool", "tool_name": "Steganography Creator", "prompts": [
                {"title": "Steganography Creator", "label": "Media Type (image/audio):", "key": "media_type", "type": "text"},
                {"title": "Steganography Creator", "label": "Input Path (image or WAV audio):", "key": "input_path", "type": "text"},
                {"title": "Steganography Creator", "label": "Message to Hide:", "key": "message", "type": "multiline"},
                {"title": "Steganography Creator", "label": "Output Path (for stego media):", "key": "output_path", "type": "text"}
            ], "description": "Hides messages within image or WAV audio files using LSB steganography.", "tags": ["steganography", "creator", "lsb", "hide"]},
            "File Carving": {"type": "generic_tool", "tool_name": "File Carving", "prompts": [
                {"title": "File Carving", "label": "Disk Image Path:", "key": "disk_image_path", "type": "text"},
                {"title": "File Carving", "label": "Output Directory for Carved Files:", "key": "output_directory", "type": "text"},
                {"title": "File Carving", "label": "File Type to Carve (JPEG, PNG, WAV, or leave blank for all):", "key": "file_type_to_carve", "type": "text", "optional": True}
            ], "description": "Recovers deleted or hidden files from disk images by scanning for file signatures.", "tags": ["file carving", "data recovery", "disk forensics", "hidden data"]},
        },
        "Memory Forensics": {
            "Memory Forensics (Volatility)": {"type": "custom_window", "handler": VolatilityWindow, "description": "Advanced memory analysis framework for RAM dumps.", "tags": ["memory", "ram", "volatility"]},
        },
        "Network Forensics": {
            "Packet Sniffer": {"type": "generic_tool", "tool_name": "Packet Sniffer", "prompts": [
                {"title": "Packet Sniffer - Count", "label": "Number of packets to capture (default: 10):", "key": "count", "type": "int", "default": "10"},
                {"title": "Packet Sniffer - Timeout", "label": "Timeout in seconds (default: 15):", "key": "timeout", "type": "int", "default": "15"},
                {"title": "Packet Sniffer - Interface", "label": "Network interface to sniff on (optional, ask AI for list):", "key": "interface", "type": "text", "default": ""},
                {"title": "Packet Sniffer - BPF Filter", "label": "BPF Filter string (optional, e.g., 'port 80'):", "key": "bpf_filter", "type": "text", "default": ""}
            ], "description": "Captures and analyzes live network traffic.", "tags": ["network", "pcap", "traffic"]},
        },
        "Mobile Forensics": {
            "iOS Photo Recovery": {"type": "generic_tool", "tool_name": "iOS Photo Recovery", "prompts": [{"title": "Input for iOS Photo Recovery", "label": "Enter iTunes backup directory path:", "key": "backup_path", "type": "text"}], "description": "(SIMULATED) Recovers photos from iOS backups.", "tags": ["ios", "mobile", "photos"]},
            "Android Photo Recovery": {"type": "generic_tool", "tool_name": "Android Photo Recovery", "prompts": [{"title": "Input for Android Photo Recovery", "label": "Enter Android backup/image directory path:", "key": "android_backup_path", "type": "text"}], "description": "(SIMULATED) Recovers photos from Android backups/images.", "tags": ["android", "mobile", "photos"]},
            "Mobile Forensics App": {"type": "custom_window", "handler": MobileForensicsWindow, "description": "Integrated suite for mobile device analysis.", "tags": ["mobile", "device", "analysis"]},
            "AXIOM Parser": {"type": "generic_tool", "tool_name": "AXIOM Parser", "prompts": [{"title": "Input for AXIOM Parser", "label": "Enter AXIOM export file path (.json or .case):", "key": "file_path", "type": "text"}], "description": "(SIMULATED) Parses Magnet AXIOM export files for mobile device data.", "tags": ["mobile", "axiom", "parsing", "data-extraction"]},
            "Chip-Off Decoder": {"type": "generic_tool", "tool_name": "Chip-Off Decoder", "prompts": [{"title": "Input for Chip-Off Decoder", "label": "Enter raw chip-off dump file path:", "key": "dump_path", "type": "text"}], "description": "(SIMULATED) Analyzes raw NAND chip-off dumps to identify partitions and reconstruct file systems.", "tags": ["mobile", "chip-off", "nand", "data-recovery"]},
            "Oxygen Bridge": {"type": "generic_tool", "tool_name": "Oxygen Bridge", "prompts": [{"title": "Input for Oxygen Bridge", "label": "Enter path to Oxygen Forensics data (e.g., extracted mobile data folder):", "key": "path", "type": "text"}], "description": "(SIMULATED) Identifies and parses SQLite databases from common messaging applications in Oxygen Forensics exports.", "tags": ["mobile", "oxygen", "sqlite", "messaging"]},
            "UFED Loader": {"type": "generic_tool", "tool_name": "UFED Loader", "prompts": [{"title": "Input for UFED Loader", "label": "Enter UFED export path (file or folder):", "key": "path", "type": "text"}], "description": "(SIMULATED) Parses UFED (Universal Forensic Extraction Device) export files or folders.", "tags": ["mobile", "ufed", "extraction", "parsing"]},
        },
        "Disk Analysis": {
            "Disk Analysis (SleuthKit)": {"type": "custom_window", "handler": SleuthkitWindow, "description": "Utilizes The Sleuth Kit for disk image analysis.", "tags": ["disk", "filesystem", "sleuthkit"]},
            "Artifact Extractor (BulkExtractor)": {"type": "custom_window", "handler": BulkExtractorWindow, "description": "Scans disk images for email addresses, credit card numbers, and other sensitive information.", "tags": ["disk", "artifacts", "pci", "email"]},
        },
    }

    def __init__(self):
        super().__init__()
        self.config = {}
        self._load_config()

        self.setWindowTitle("FORENSIC X — AI Task Force")
        self.setObjectName("MainWindow")
        self.setGeometry(160, 80, 1600, 1000)
        self.setDockNestingEnabled(True)

        # --- AI Agent Initialization ---
        self.agent = Agent(name="FORENSIC X") # Single, default agent

        # Ensure the generic agent starts with a clean memory on app boot
        self.agent.memory.clear_runtime_memory()

        self.summarizer = Summarizer()
        self.last_ai_reply = ""
        self.tools = {}
        self.thread_refs = []
        self.tool_windows = {}
        self.is_speaking = False
        
        # Singleton window instances
        self.dev_hub_window = None
        self.timeline_window = None
        self.case_window = None
        self.file_preview_window = None
        self.command_center_window = None
        self.tool_launcher = None
        self.conference_room_window = None
        
        # Core feature backends
        self.conference_room: Optional[ConferenceManager] = None # Updated type hint to ConferenceManager
        self.window_manager = None

        # System components
        self.wake_word_detector = WakeWordDetector(callback=self._on_wake_word_detected)
        self.wake_word_worker = None
        self.wake_word_thread = None
        self.continuous_listening_active = False

        self.registry_monitor = None
        self.registry_monitor_thread = None
        self.registry_monitor_window = None
        self.filesystem_monitor = None
        self.filesystem_monitor_thread = None
        self.filesystem_monitor_window = None

        self.allow_llm_voice_prompts = False

        self._init_features()
        self.build_ui()
        self._load_tools()

        self.jarvis_hud = self.findChild(JarvisCircle)
        if self.jarvis_hud: self.jarvis_hud.set_state(AnimationState.IDLE)

        QTimer.singleShot(100, self.greet_user)
        # QTimer.singleShot(1000, self.start_wake_word_detector)
        QTimer.singleShot(2000, lambda: setattr(self, 'allow_llm_voice_prompts', True))
    
    def _init_features(self):
        """Initialize backend features."""
        # self.conference_room = ConferenceManager(self.conference_agents) # Initialize ConferenceManager with specialized agents
        self.window_manager = WindowManager(self)

    def _load_config(self):
        config_path = os.path.join(os.path.dirname(__file__), "..", "config.json")
        try:
            with open(config_path, "r") as f:
                self.config = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            logging.error("Could not load or parse config.json: %s. Using empty config.", e)
            self.config = {}

    def add_new_chat_tab(self):
        # This function is now obsolete as we use a single chat view.
        # It's kept to prevent errors if called, but does nothing.
        pass

    def _on_wake_word_detected(self):
        logging.debug("_on_wake_word_detected called.")
        QTimer.singleShot(0, self.handle_wake_word)

    def handle_wake_word(self):
        logging.debug("handle_wake_word triggered in main thread.")
        if self.continuous_listening_active:
            self.stop_wake_word_detector()
            self.voice_ask_for_command()

    def greet_user(self):
        # self.ask_ai("Greetings. Introduce yourself and the team.")
        if self.chat_view:
            self.chat_view.append("<i>Welcome to FORENSIC X. System is online.</i>")

    def _load_tools(self):
        tools_dir = "tools"
        if not os.path.isdir(tools_dir):
            return

        for filename in os.listdir(tools_dir):
            if filename.endswith(".py") and not filename.startswith("__"):
                module_name = filename[:-3]
                try:
                    module = __import__(f"tools.{module_name}", fromlist=[module_name])
                    if hasattr(module, "TOOL_NAME") and hasattr(module, "run"):
                        self.tools[module.TOOL_NAME] = module.run
                        logging.info("Loaded tool: %s", module.TOOL_NAME)
                except Exception as e:
                    logging.error("Failed to load tool %s: %s", module_name, e)

    def ask_ai(self, prompt: str):
        if not self.agent:
            logging.error("AI agent is not initialized.")
            return

        if self.jarvis_hud:
            self.jarvis_hud.set_state(AnimationState.THINKING)

        worker = AIWorker(prompt, self.agent)
        
        worker.finished.connect(self.ai_response)
        worker.finished.connect(worker.quit)
        worker.finished.connect(worker.deleteLater)
        worker.finished.connect(lambda: self.thread_refs.remove(worker)) 

        self.thread_refs.append(worker) 
        worker.start()

    def ai_response(self, response: dict):
        logging.info(f"AI response received in UI: {response}")
        if self.agent:
            self.agent.memory.save_conversation()

        response_type = response.get("type")
        response_data = response.get("data")

        if response_type == "tool":
            tool_name = response_data.get("name")
            args = response_data.get("args", {})
            if tool_name:
                self.run_tool(tool_name, args)
            else:
                self.chat_view.append("<b>AI:</b> I decided to use a tool, but I couldn't determine which one.")
        
        elif response_type == "reply":
            self.last_ai_reply = response_data
            if self.chat_view:
                formatted_reply = f"<div class='ai-message'><b>AI:</b> {response_data}</div>"
                self.chat_view.append(formatted_reply)
        else:
            self.chat_view.append("<b>AI:</b> I'm sorry, I encountered an internal communication error.")

        if self.jarvis_hud:
            self.jarvis_hud.set_state(AnimationState.IDLE)


    def _execute_shell_command_action(self, command: str):
        logging.debug("Executing shell command action: %s", command)
        if self.chat_view:
            self.chat_view.append(f"<i>[Executing shell command: `{command}`...]</i>")
            self.chat_view.append("<b>AI:</b> Shell command execution is not yet implemented as a standalone tool.")

    def run_tool(self, tool_name: str, args=None):
        logging.info("Running tool: %s with args: %s", tool_name, args)

        if tool_name in self.tool_windows and not self.tool_windows[tool_name].isHidden():
            self.tool_windows[tool_name].raise_()
            self.tool_windows[tool_name].activateWindow()
            return

        if tool_name in self.tools:
            if self.jarvis_hud:
                self.jarvis_hud.set_state(AnimationState.TOOL_ACTIVE)
            if self.chat_view:
                self.chat_view.append(f"<i>[Executing tool: {tool_name} in a new dock...]</i>")
            
            tool_dock_window = BaseToolWindow(tool_name, self.agent.memory, self)
            self.tool_windows[tool_name] = tool_dock_window
            
            self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, tool_dock_window)

            tool_fn = self.tools[tool_name]
            
            worker = ToolRunnerWorker(tool_name, tool_fn, args)
            
            worker.result_ready.connect(self.handle_tool_result)
            worker.finished.connect(worker.deleteLater)
            worker.finished.connect(lambda: self.thread_refs.remove(worker)) 
            worker.finished.connect(lambda: self.jarvis_hud.set_state(AnimationState.IDLE) if self.jarvis_hud else None)

            self.thread_refs.append(worker) 
            worker.start()
        else:
            if self.chat_view:
                self.chat_view.append(f"<b>AI:</b> I can't find the tool '{tool_name}'.")

    def handle_tool_result(self, tool_name, result):
        window = self.tool_windows.get(tool_name)
        if not window:
            logging.error("Received result for unknown tool window: %s", tool_name)
            return

        if result.startswith("[TOOL ERROR]"):
            if self.chat_view:
                self.chat_view.append(f"<b>Tool Error in {tool_name}:</b> {result}")
            window.set_output(result) 
        else:
            window.set_output(result)
            # Summarize with the Analyst
            summary_prompt = f"The tool '{tool_name}' has been executed. Here is the output. Provide a concise, factual summary of the key findings:\n\n---\n{result}\n---"
            self.ask_specific_agent(summary_prompt, "Analyst")
            
    def ask_specific_agent(self, prompt: str, agent_name: str):
        # This method is now a wrapper around ask_ai to maintain compatibility
        # with parts of the code that used to call specific agents.
        # The agent_name is ignored.
        logging.debug(f"Rerouting specific agent prompt for '{agent_name}' to main AI.")
        self.ask_ai(prompt)

    def start_wake_word_detector(self):
        if self.wake_word_detector and not self.wake_word_detector.is_listening():
            logging.debug("Starting Wake Word Detector thread.")
            self.wake_word_thread = QThread()
            self.wake_word_worker = WakeWordWorker(self.wake_word_detector)
            self.wake_word_worker.moveToThread(self.wake_word_thread)
            self.wake_word_thread.started.connect(self.wake_word_worker.run)
            self.wake_word_worker.wake_word_detected.connect(self.handle_wake_word)
            self.wake_word_thread.finished.connect(self.wake_word_thread.deleteLater)
            self.wake_word_thread.finished.connect(lambda: self.thread_refs.remove(self.wake_word_thread))
            self.thread_refs.append(self.wake_word_thread)
            self.wake_word_thread.start()
            self.continuous_listening_active = True
            if self.chat_view:
                self.chat_view.append("<i>[Listening for wake word 'Jarvis']</i>")
            if self.jarvis_hud:
                self.jarvis_hud.set_state(AnimationState.IDLE) 

    def stop_wake_word_detector(self):
        if self.wake_word_detector and self.wake_word_detector.is_listening():
            logging.debug("Stopping Wake Word Detector.")
            self.wake_word_detector.stop()
            if self.wake_word_thread and self.wake_word_thread.isRunning():
                self.wake_word_thread.quit()
                self.wake_word_thread.wait() 
            self.continuous_listening_active = False
            if self.chat_view:
                self.chat_view.append("<i>[Wake word listening stopped]</i>")

    def toggle_continuous_listening(self, checked):
        if checked:
            self.start_wake_word_detector()
        else:
            self.stop_wake_word_detector()

    def voice_ask_for_command(self):
        if self.chat_view:
            self.chat_view.append("<i>[Listening for command...]</i>")
        if self.jarvis_hud:
            self.jarvis_hud.set_state(AnimationState.LISTENING)

        thread = QThread()
        worker = VoiceWorker()
        worker.moveToThread(thread)

        thread.started.connect(worker.run)
        worker.finished.connect(self.voice_result)
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(lambda: self.thread_refs.remove(thread))

        self.thread_refs.append(thread)
        thread.start()

    def voice_result(self, text):
        if not self.allow_llm_voice_prompts: return
        if self.jarvis_hud: self.jarvis_hud.set_state(AnimationState.IDLE)
            
        if not text:
            if self.chat_view:
                self.chat_view.append("<i>[Voice Error: Could not understand audio.]</i>")
            self.speak("I didn't quite catch that.", speed_multiplier=1.1)
            self.start_wake_word_detector()
            return

        if self.chat_view:
            self.chat_view.append(f"<b>You:</b> {text}")
        self.ask_ai(text)
        self.is_speaking = False

    def speak(self, text, speed_multiplier=1.0):
        if self.is_speaking: return
        self.is_speaking = True
        worker = SpeakWorker(text, speed_multiplier)
        worker.started.connect(lambda: self.jarvis_hud.set_state(AnimationState.SPEAKING) if self.jarvis_hud else None)
        worker.finished.connect(lambda: self.jarvis_hud.set_state(AnimationState.IDLE) if self.jarvis_hud else None)
        worker.finished.connect(worker.quit)
        worker.finished.connect(worker.deleteLater)
        worker.finished.connect(lambda: self.thread_refs.remove(worker))
        worker.finished.connect(lambda: setattr(self, 'is_speaking', False))

        self.thread_refs.append(worker)
        worker.start()

    def speak_last(self):
        if not self.last_ai_reply: self.speak("There is nothing for me to say.", speed_multiplier=1.1)
        else: self.speak(self.last_ai_reply, speed_multiplier=1.1)

    def create_new_case(self):
        self.open_case_manager()

    def run_sysinternals_tool(self, tool_exe: str):
        """Launches a tool from the Sysinternals Suite."""
        sysinternals_path = self.config.get("sysinternals_suite_path")
        if not sysinternals_path:
            if self.chat_view:
                self.chat_view.append("<b>System Error:</b> 'sysinternals_suite_path' not set in config.json.")
            return

        # Create an absolute path if the configured path is relative
        if not os.path.isabs(sysinternals_path):
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            sysinternals_path = os.path.join(base_dir, sysinternals_path)
            
        tool_path = os.path.join(sysinternals_path, tool_exe)
        
        if not os.path.exists(tool_path):
            if self.chat_view:
                self.chat_view.append(f"<b>System Error:</b> Could not find '{tool_exe}' at '{tool_path}'.")
            return

        try:
            if self.chat_view:
                self.chat_view.append(f"<i>[Launching Sysinternals tool: {tool_exe}...]</i>")
            # Use Popen for non-blocking execution, allowing the GUI to remain responsive.
            subprocess.Popen([tool_path])
        except Exception as e:
            logging.error(f"Failed to launch Sysinternals tool '{tool_exe}': {e}")
            if self.chat_view:
                self.chat_view.append(f"<b>Execution Error:</b> Failed to launch '{tool_exe}'. Reason: {e}")

    def run_sift_shell_tool(self):
        # Implementation details... (omitted for brevity, remains unchanged)
        pass

    def run_tool_from_button_by_name(self, tool_name: str):
        """Finds a tool by its name in the TOOL_CONFIGS and launches it."""
        logging.debug(f"Attempting to launch tool '{tool_name}' from button.")
        for category, tools in self.TOOL_CONFIGS.items():
            if tool_name in tools:
                config = tools[tool_name]
                tool_type = config.get("type")
                logging.debug(f"Found tool '{tool_name}' with type '{tool_type}'.")

                if tool_type == "generic_tool":
                    if "prompts" in config:
                        self._launch_generic_tool_with_prompts(config)
                    else:
                        # For generic tools without prompts, run directly
                        self.run_tool(config.get("tool_name", tool_name), args={})
                elif tool_type == "custom_window":
                    self._launch_custom_tool_window(config["handler"], tool_name)
                elif tool_type == "sysinternals_gui":
                    self.run_sysinternals_tool(config["tool_exe"])
                elif tool_type == "method_call":
                    handler_name = config.get("handler")
                    if handler_name and hasattr(self, handler_name):
                        getattr(self, handler_name)()
                    else:
                        logging.error(f"Method call handler '{handler_name}' not found for tool '{tool_name}'.")
                else:
                    logging.warning(f"Tool '{tool_name}' has an unknown type: '{tool_type}'.")
                return # Exit after finding and launching the tool
        
        logging.error(f"Tool '{tool_name}' not found in TOOL_CONFIGS.")
        if self.chat_view:
            self.chat_view.append(f"<b>System Error:</b> Could not find configuration for tool '{tool_name}'.")

    def _launch_custom_tool_window(self, window_class, tool_name):
        # Implementation details... (omitted for brevity, remains unchanged)
        pass

    def _launch_generic_tool_with_prompts(self, config):
        """Handles launching a generic tool that requires user input via prompts."""
        tool_name = config["tool_name"]
        prompts = config.get("prompts", [])
        args = {}
        
        for prompt_info in prompts:
            # Skip optional prompts for now, or handle them differently
            if prompt_info.get("optional"):
                continue

            # Handle different prompt types
            prompt_type = prompt_info.get("type", "text")
            title = prompt_info.get("title", f"Input for {tool_name}")
            label = prompt_info.get("label", "Enter value:")
            key = prompt_info.get("key")

            if not key:
                logging.error(f"Prompt for tool '{tool_name}' is missing a 'key'.")
                continue

            if prompt_type == "text":
                text, ok = QInputDialog.getText(self, title, label)
                if ok and text:
                    args[key] = text
                else:
                    # User cancelled or entered empty string for a required prompt
                    logging.info(f"Tool '{tool_name}' launch cancelled by user.")
                    return
            # Add other prompt types here (e.g., int, multiline) if needed

        logging.debug(f"Collected arguments for tool '{tool_name}': {args}")
        self.run_tool(tool_name, args)

    def toggle_registry_monitor(self, checked):
        self.btn_reg_monitor.setProperty("active", checked)
        self.btn_reg_monitor.style().unpolish(self.btn_reg_monitor)
        self.btn_reg_monitor.style().polish(self.btn_reg_monitor)

        if checked:
            if not self.registry_monitor_thread:
                hive = winreg.HKEY_CURRENT_USER
                key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
                
                self.registry_monitor_thread = QThread()
                self.registry_monitor = RegistryMonitor(hive=hive, key_to_watch=key_path, poll_interval=3)
                self.registry_monitor.moveToThread(self.registry_monitor_thread)

                self.registry_monitor.change_detected.connect(self.handle_registry_event)
                self.registry_monitor_thread.started.connect(self.registry_monitor.start)
                
                self.registry_monitor_thread.start()
                if self.chat_view:
                    self.chat_view.append(f"<i>[Registry Monitor ACTIVATED on: HKCU\\{key_path}]</i>")
        else:
            if self.registry_monitor and self.registry_monitor_thread:
                self.registry_monitor.stop()
                self.registry_monitor_thread.quit()
                self.registry_monitor_thread.wait()
                self.registry_monitor_thread = None
                self.registry_monitor = None
                if self.chat_view:
                    self.chat_view.append("<i>[Registry Monitor DEACTIVATED]</i>")

    def handle_registry_event(self, event_data):
        """Handles registry events reported by the monitor."""
        logging.info("Registry event received: %s", event_data)
        
        status = event_data.get('status')
        key_path = event_data.get('key_path')
        value_name = event_data.get('value_name')
        value_data = event_data.get('value_data')

        prompt = f"A registry change was detected in a monitored key. Analyze the significance of this event. Status: {status}, Key Path: {key_path}, Value Name: {value_name}, Value Data: {value_data}"
        self.ask_specific_agent(prompt, "Technician")

    def toggle_filesystem_monitor(self, checked):
        self.btn_fs_monitor.setProperty("active", checked)
        self.btn_fs_monitor.style().unpolish(self.btn_fs_monitor)
        self.btn_fs_monitor.style().polish(self.btn_fs_monitor)

        if checked:
            if not self.filesystem_monitor_thread:
                # Define a directory to watch, e.g., the 'cases' directory
                watch_path = os.path.join(os.path.dirname(__file__), "..", "cases")
                if not os.path.exists(watch_path):
                    os.makedirs(watch_path)
                
                self.filesystem_monitor_thread = QThread()
                self.filesystem_monitor = FileSystemMonitor(watch_path)
                self.filesystem_monitor.moveToThread(self.filesystem_monitor_thread)
                
                self.filesystem_monitor.change_detected.connect(self.handle_filesystem_event)
                self.filesystem_monitor_thread.started.connect(self.filesystem_monitor.start)
                
                self.filesystem_monitor_thread.start()
                if self.chat_view:
                    self.chat_view.append(f"<i>[File System Monitor ACTIVATED on: {watch_path}]</i>")
        else:
            if self.filesystem_monitor and self.filesystem_monitor_thread:
                self.filesystem_monitor.stop()
                self.filesystem_monitor_thread.quit()
                self.filesystem_monitor_thread.wait()
                self.filesystem_monitor_thread = None
                self.filesystem_monitor = None
                if self.chat_view:
                    self.chat_view.append("<i>[File System Monitor DEACTIVATED]</i>")

    def handle_filesystem_event(self, event_data):
        """Handles file system events reported by the monitor."""
        logging.info("File system event received: %s", event_data)
        event_type = event_data.get('event_type')
        src_path = event_data.get('src_path')
        
        if event_type == 'created':
            # Notify the AI about the new file
            prompt = f"A new file was just created in a monitored directory. Analyze the significance of this event. File path: {src_path}"
            self.ask_specific_agent(prompt, "Technician")

    def closeEvent(self, event):
        """Overrides the close event to save conversations before closing."""
        if self.agent:
            logging.info(f"Saving conversation for agent: {self.agent.name}")
            self.agent.end_session()
        super().closeEvent(event)

    def clear_ai_session(self):
        """Clears the current AI session's runtime memory and saves the conversation."""
        if self.agent:
            # Optionally save the current conversation before clearing
            if self.agent.memory.get_history():
                self.agent.end_session() # This saves and then clears
                self.chat_view.append("<i>[Current conversation saved and AI session cleared.]</i>")
            else:
                self.agent.memory.clear_runtime_memory()
                self.chat_view.append("<i>[AI session cleared.]</i>")
            
            self.chat_view.clear()
            self.greet_user() # Greet the user to start fresh
        else:
            logging.error("AI agent not found to clear session.")

    def open_load_conversation_dialog(self):
        """Opens a dialog to load a past conversation and optionally resume it."""
        if not self.agent:
            logging.error("Cannot load conversation, AI agent not initialized.")
            return
            
        conversations_dir = self.agent.memory.conversations_dir
        
        file_dialog = QFileDialog(self)
        file_dialog.setDirectory(conversations_dir)
        file_dialog.setNameFilter("JSON conversations (*.json)")
        file_dialog.setWindowTitle("Load Conversation")
        
        if file_dialog.exec():
            selected_files = file_dialog.selectedFiles()
            if selected_files:
                file_path = selected_files[0]
                loaded_conversation_data = self.agent.memory.load_conversation(file_path)
                
                if loaded_conversation_data and "messages" in loaded_conversation_data:
                    self.chat_view.clear()
                    self.chat_view.append(f"--- Loaded Conversation from {os.path.basename(file_path)} ---")
                    for message in loaded_conversation_data["messages"]:
                        role = message.get("role", "unknown").capitalize()
                        content = message.get("content", "")
                        self.chat_view.append(f"<div class='{role.lower()}-message'><b>{role}:</b> {content}</div>")
                    self.chat_view.append("--- End of Loaded Conversation ---")

                    # Ask user if they want to resume this chat
                    reply = QMessageBox.question(self, 'Resume Conversation',
                        "Do you want to resume this conversation? If yes, the last 5 messages will be added to the active AI's memory.",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
                    
                    if reply == QMessageBox.StandardButton.Yes:
                        self.agent.memory.clear_runtime_memory() # Clear current session first
                        # Add last 5 messages to the current agent's memory
                        messages_to_resume = loaded_conversation_data["messages"][-5:]
                        for msg in messages_to_resume:
                            self.agent.memory.add_message(msg["role"], msg["content"])
                        self.chat_view.append("<i>[Conversation resumed with the last 5 messages added to AI memory.]</i>")

                else:
                    self.chat_view.append(f"<i>[Failed to load or parse conversation from {os.path.basename(file_path)}.]</i>")

    def open_dev_hub(self):
        if not self.dev_hub_window: self.dev_hub_window = DevHubWindow(self)
        self.dev_hub_window.show()

    def send_prompt(self):
        text = self.prompt_box.text().strip()
        if not text: return

        logging.info(f"Sending prompt to AI: '{text}'")
        if self.chat_view:
            self.chat_view.append(f"<div class='user-message'><b>You:</b> {text}</div>")
        self.prompt_box.clear()
        self.ask_ai(text)
        
    def build_ui(self):
        main_chat_panel = QFrame()
        main_chat_panel.setObjectName("mainPanel")
        mp_layout = QVBoxLayout(main_chat_panel)

        self.chat_view = QTextEdit()
        self.chat_view.setReadOnly(True)
        mp_layout.addWidget(self.chat_view)

        input_bar = QHBoxLayout()
        self.prompt_box = QLineEdit()
        self.prompt_box.returnPressed.connect(self.send_prompt)
        input_bar.addWidget(self.prompt_box)
        btn_send = QPushButton("Send")
        btn_send.clicked.connect(self.send_prompt)
        input_bar.addWidget(btn_send)
        mp_layout.addLayout(input_bar)
        
        self.setCentralWidget(main_chat_panel)

        # --- Sidebar Navigation Dock (Permanent) ---
        sidebar_dock = QDockWidget("Navigation", self)
        sidebar_dock.setObjectName("NavigationDock")
        # Make the navigation dock permanent
        sidebar_dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        
        sidebar_widget = QWidget()
        sidebar_widget.setObjectName("navigation-sidebar")
        sidebar_dock.setWidget(sidebar_widget)
        
        sidebar_layout = QVBoxLayout(sidebar_widget)
        sidebar_layout.setContentsMargins(10, 5, 10, 10)
        sidebar_layout.setSpacing(0)

        title = QLabel("FORENSIC X")
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        sidebar_layout.addWidget(title)
        
        try:
            hud = JarvisCircle()
            hud.setFixedSize(160, 160)
            sidebar_layout.addWidget(hud, alignment=Qt.AlignmentFlag.AlignHCenter)
        except Exception:
            sidebar_layout.addWidget(QLabel("[HUD Failed]"))
        
        # --- Grouping Frames ---
        def create_group_title(text):
            label = QLabel(text.upper())
            label.setObjectName("sidebar-group-title")
            return label

        # Main Views Group
        sidebar_layout.addWidget(create_group_title("Main Views"))
        btn_cmd_center = QPushButton("📈 Command Center")
        btn_cmd_center.clicked.connect(self.open_command_center)
        sidebar_layout.addWidget(btn_cmd_center)
        btn_case_manager = QPushButton("📂 Case Manager")
        btn_case_manager.clicked.connect(self.open_case_manager)
        sidebar_layout.addWidget(btn_case_manager)
        btn_timeline = QPushButton("⏳ Timeline Visualizer")
        btn_timeline.clicked.connect(self.open_timeline)
        sidebar_layout.addWidget(btn_timeline)
        btn_file_previewer = QPushButton("👁️ File Previewer")
        btn_file_previewer.clicked.connect(self.open_file_previewer)
        sidebar_layout.addWidget(btn_file_previewer)

        # Tools Group
        sidebar_layout.addWidget(create_group_title("Tools"))
        btn_open_launcher = QPushButton("🚀 Tool Launcher")
        btn_open_launcher.clicked.connect(self.open_tool_launcher)
        sidebar_layout.addWidget(btn_open_launcher)
        
        # Monitors Group
        sidebar_layout.addWidget(create_group_title("Monitors"))
        self.btn_reg_monitor = QPushButton("Registry Monitor")
        self.btn_reg_monitor.setCheckable(True)
        self.btn_reg_monitor.clicked.connect(self.toggle_registry_monitor)
        sidebar_layout.addWidget(self.btn_reg_monitor)
        self.btn_fs_monitor = QPushButton("File System Monitor")
        self.btn_fs_monitor.setCheckable(True)
        self.btn_fs_monitor.clicked.connect(self.toggle_filesystem_monitor)
        sidebar_layout.addWidget(self.btn_fs_monitor)

        # Development Group
        sidebar_layout.addWidget(create_group_title("Development"))
        btn_dev_hub = QPushButton("Development Hub")
        btn_dev_hub.setIcon(QIcon("assets/icons/dev_hub.svg"))
        btn_dev_hub.clicked.connect(self.open_dev_hub)
        sidebar_layout.addWidget(btn_dev_hub)

        # AI Session Management Group
        sidebar_layout.addWidget(create_group_title("AI Session Management"))
        btn_clear_ai_session = QPushButton("🗑️ Clear AI Session")
        btn_clear_ai_session.clicked.connect(self.clear_ai_session)
        sidebar_layout.addWidget(btn_clear_ai_session)
        btn_load_conversation = QPushButton("📂 Load Conversation")
        btn_load_conversation.clicked.connect(self.open_load_conversation_dialog)
        sidebar_layout.addWidget(btn_load_conversation)
        
        sidebar_layout.addStretch(1)

        # Voice Group (at the bottom)
        sidebar_layout.addWidget(create_group_title("Voice Control"))
        self.btn_continuous_voice = QPushButton("🎤 Toggle Voice Command")
        self.btn_continuous_voice.setCheckable(True)
        self.btn_continuous_voice.clicked.connect(self.toggle_continuous_listening)
        sidebar_layout.addWidget(self.btn_continuous_voice)
        btn_speak = QPushButton("🔊 Speak Last Reply")
        btn_speak.clicked.connect(self.speak_last)
        sidebar_layout.addWidget(btn_speak)

        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, sidebar_dock)

    def close_chat_tab(self, index):
        # Now obsolete, but kept to prevent errors
        pass
    




    # ... (Singleton Window Handlers and other methods remain unchanged) ...
    def open_singleton_window(self, window_attr, window_class, *args, **kwargs):
        """Generic method to open a singleton window, ensuring only one instance exists."""
        window = getattr(self, window_attr)

        if window is None or not window.isVisible():
            ctor_kwargs = {'parent': self}
            if window_class is AdvancedToolLauncherWindow:
                window = window_class(*args, **ctor_kwargs, **kwargs)
            else:
                window = window_class(*args, **ctor_kwargs)
            
            setattr(self, window_attr, window)

            if isinstance(window, AdvancedToolLauncherWindow):
                window.tool_launch_requested.connect(self._handle_tool_launch_request)

            window.destroyed.connect(lambda: setattr(self, window_attr, None))
            
            new_pos = self.window_manager.get_new_window_position(window.size())
            window.move(new_pos)
            window.show()
        else:
            window.raise_()
            window.activateWindow()

    def open_command_center(self): self.open_singleton_window("command_center_window", CommandCenterWindow)
    def open_case_manager(self): self.open_singleton_window("case_window", CaseWindow)
    def open_timeline(self): self.open_singleton_window("timeline_window", TimelineWindow)
    def open_tool_launcher(self): self.open_singleton_window("tool_launcher", AdvancedToolLauncherWindow, self.TOOL_CONFIGS)
    
    def open_file_previewer(self, file_path=None):
        if self.file_preview_window is None or not self.file_preview_window.isVisible():
            self.file_preview_window = FilePreviewWindow(file_path=file_path, parent=self)
            self.file_preview_window.destroyed.connect(lambda: setattr(self, "file_preview_window", None))
            
            new_pos = self.window_manager.get_new_window_position(self.file_preview_window.size())
            self.file_preview_window.move(new_pos)
            self.file_preview_window.show()
        else:
            if file_path: self.file_preview_window.load_file(file_path)
            self.file_preview_window.raise_()
            self.file_preview_window.activateWindow()

    def _handle_tool_launch_request(self, tool_name: str):
        self.run_tool_from_button_by_name(tool_name)
