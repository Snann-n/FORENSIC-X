# FORENSIC X Project Overview

## Project Type
This is a Python-based software project implementing a digital forensics application with an AI agent and a rich graphical user interface (GUI) built with PyQt6.

## Project Purpose
FORENSIC X is designed as a Tier-4 Forensic AI system, an Ultra Black-Ops Command Center for digital forensic analysis. It provides a comprehensive suite of tools, real-time monitoring capabilities, and an AI agent for advanced data processing and automation in a BlackOps HUD-themed environment.

## Main Technologies
*   **Frontend:** PyQt6 for the GUI, with custom styling (`theme.qss`) and animations (JarvisCircle).
*   **Backend/Logic:** Python.
*   **AI/LLM:** Ollama, currently configured to use the `llama3` model for AI agent planning and conversational replies.
*   **Voice Integration:** `pyttsx3` for text-to-speech and `SpeechRecognition` with Google Speech Recognition for speech-to-text.
*   **System Interaction:** `psutil`, `scapy` (requires Npcap), `winreg` for system monitoring and forensic data extraction.
*   **Image Processing:** `Pillow`, `pytesseract` (requires Tesseract OCR).
*   **File Monitoring:** `watchdog`.
*   **Networking:** `requests`.

## Architecture
The project is modularly organized into the following key components:
*   **`ai/`**: Manages AI agent logic, including `agent.py` (main agent), `planner.py` (tool selection), `memory_manager.py` (context handling), and `llm_integration.py` (Ollama client).
*   **`core/`**: Contains core functionalities such as `case_manager.py`, `db.py`, `evidence.py`, and `utils.py`.
*   **`monitor/`**: Implements real-time system monitoring services like `registry_monitor.py` and `filesystem_monitor.py`.
*   **`tools/`**: Houses individual forensic tools, each with a `run` function, such as `usb_history.py`, `event_logs.py`, `packet_sniffer.py`, and the newly added `registry_hunter.py`.
*   **`voice/`**: Manages voice input and output with `voice_engine.py`.
*   **`ui/`**: Contains all GUI components, including `main_window.py` (main application window), `splash.py` (splash screen), `tool_window.py` (generic tool window, now inheriting from `BaseToolWindow`), `base_tool_window.py` (styled base for tool windows), and `jarvis_animation.py`.
*   **`assets/`**: Stores fonts, HUD elements, icons, and splash screen frames.
*   **`main.py`**: The application's entry point.

## Building and Running

### Prerequisites
*   Python 3.x
*   Npcap (for Packet Sniffer tool - download from [https://npcap.com/](https://npcap.com/))
*   Tesseract OCR (for OCR Tool - download from [https://github.com/tesseract-ocr/tesseract](https://github.com/tesseract-ocr/tesseract) and ensure it's in PATH)
*   Ollama server running locally with `llama3` model (or other configured model).

### Installation
1.  **Clone the repository.**
2.  **Install Python dependencies:**
    ```bash
    .\venv\Scripts\pip install -r requirements.txt
    ```
    (Ensure virtual environment is activated, or adjust path to `pip`).

### Running the Application
```bash
.\venv\Scripts\python main.py
```

## Development Conventions
*   **Language:** Python 3.x
*   **GUI Framework:** PyQt6
*   **AI Integration:** Ollama client with `llama3` model.
*   **Error Handling:** Tools are expected to return detailed string messages for errors (e.g., `[TOOL ERROR] <ErrorType> - <ErrorMessage>`).
*   **Tool Execution:** Tools are executed in separate `QThread`s to prevent UI blocking. Their outputs are displayed in dedicated `ToolWindow` instances and, for errors, also in the main chat view.
*   **Styling:** Custom CSS (`theme.qss`) and object names (`#BaseToolWindow`, `#TitleBar`) are used for a consistent "BlackOps HUD" aesthetic.

## Recent Changes (from DEVELOPMENT_LOG.md)
*   **AI Tool Activation Logic (More Deliberate Tool Launch):**
    *   Updated `ai/llm_integration.py` prompt to require explicit action keywords (e.g., "run", "execute") for tool selection.
    *   Added keyword-based safeguard in `ai/agent.py` to prevent unintentional tool execution.
*   **Application Startup Behavior (Controlled Initial Greeting):**
    *   Implemented `greet_user` method in `ui/main_window.py` for a controlled AI greeting on startup.
    *   Used `QTimer.singleShot` to delay greeting until UI is ready and imported `QTimer`.
*   **Improved Tool Error Reporting & Debugging:**
    *   Enhanced exception handling in all `tools/` to return descriptive error messages (e.g., `[TOOL ERROR] <ExceptionType> - <Message>`).
    *   Added extensive debug logging in `ui/main_window.py` (`ToolRunnerWorker` and `run_tool`) to trace tool execution.
    *   Refactored `ToolRunnerWorker` to directly inherit from `QThread` for robust asynchronous execution.
    *   Implemented `handle_tool_result` in `ui/main_window.py` to display tool outputs/errors in both dedicated tool windows and the main chat.
*   **New Tool: Registry Hunter:**
    *   Created `tools/registry_hunter.py`.
    *   Added UI integration in `ui/main_window.py` with `registry_monitor.svg` icon.
    *   Implemented functionality to query common Registry `Run` keys (startup programs).
    *   Implemented functionality to query `RecentDocs` (recently opened documents).
*   **Project Stability & Voice Integration Enhancements:**
    *   **Fixed `knowledge_base.json` Decoding Errors**: Corrected syntax and structure issues in the `knowledge_base.json` file, resolving application startup failures related to JSON parsing.
    *   **Resolved Piper TTS Integration Issues**: Addressed errors in `voice/voice_engine.py` by correctly implementing audio synthesis using `PiperVoice.synthesize` and `AudioChunk.audio_int16_bytes`, enabling functional text-to-speech.
    *   **Eliminated UI Alpha Channel Warnings**: Fixed `QColor::setAlpha: invalid value -1` warnings in `ui/jarvis_animation.py` by ensuring alpha values are properly clamped, leading to cleaner console output.
    *   **Adjusted AI Voice Speed**: Implemented a `speed_multiplier` in `voice/voice_engine.py` and integrated it into `ui/main_window.py` to allow for a slower, more casual AI voice output.
*   **Enhanced Reporting Feature (Initial Implementation):**
    *   **Introduced `core/reporting.py`**: Created a new module to centralize HTML report generation logic using Jinja2 templates.
    *   **Integrated Reporting with `BaseToolWindow`**: Added a "Generate Report" button to all tool windows (via `ui/base_tool_window.py`) to trigger report creation.
    *   **Automated `USB History` Report Generation**: Modified `tools/usb_history.py` to automatically generate an HTML report after execution, saving it to a new `cases` directory and appending the report path to the tool's output.
