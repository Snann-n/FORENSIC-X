# FORENSIC X Development Log

This log summarizes the key changes and debugging efforts undertaken to improve the FORENSIC X application.

## 1. AI Tool Activation Logic (More Deliberate Tool Launch)

**Problem:** The AI was too eager to launch tools, often running them simply when their names were mentioned in conversation rather than when explicitly commanded.

**Fixes Implemented:**
*   **`ai/llm_integration.py` Modification:** Updated the system prompt for the `generate_plan` function to explicitly instruct the AI to only select a tool if the user uses action-oriented keywords (e.g., "run", "execute", "start", "use", "launch"). New examples were added to reinforce this behavior.
*   **`ai/agent.py` Safeguard:** Implemented a keyword check in the `ask` method of the `Agent` class. This ensures that even if the planner *suggests* a tool, it will only be executed if the user's original prompt contained one of the specified action keywords. Otherwise, the AI defaults to a conversational reply.

## 2. Application Startup Behavior (Controlled Initial Greeting)

**Problem:** The application was making an unexpected AI call on startup, which sometimes led to an unintended tool launch or an immediate, unprompted AI response.

**Fixes Implemented:**
*   **`ui/main_window.py` - `greet_user` method:** Introduced a `greet_user` method in the `MainWindow` class. This method sends a simple, controlled "hello" prompt to the AI.
*   **Timed Greeting:** Used `QTimer.singleShot(100, self.greet_user)` in `MainWindow`'s `__init__` to delay the initial greeting, ensuring it occurs after the UI is fully initialized and preventing premature AI interactions.
*   **`QTimer` Import:** Added `from PyQt6.QtCore import QTimer` to `ui/main_window.py` to resolve a `NameError`.

## 3. Improved Tool Error Reporting & Debugging

**Problem:** When tools failed, their dedicated output windows were either blank or displayed generic error messages, making it difficult to diagnose the underlying issues.

**Fixes Implemented:**
*   **Enhanced Exception Handling in Tools:** Modified the `run` function in the following tools to return more descriptive error messages, including the specific exception type and its details, instead of generic "An error occurred" messages:
    *   `tools/usb_history.py`
    *   `tools/exif_tool.py`
    *   `tools/file_hash_generator.py`
    *   `tools/file_metadata.py`
    *   `tools/hex_viewer.py`
    *   `tools/ocr_tool.py`
    *   `tools/packet_sniffer.py`
    *   `tools/process_viewer.py`
    *   `tools/screen_capture.py`
*   **Extensive Debug Logging:** Added detailed `print` statements to the `ToolRunnerWorker` class and the `run_tool` method in `ui/main_window.py`. These logs now track:
    *   The start of the `ToolRunnerWorker`.
    *   The raw result (and its type) returned by the tool function.
    *   Any exceptions caught within the worker.
    *   The creation and start of the `QThread` associated with each tool.

These changes aim to make the AI's tool interaction more predictable and to provide clearer feedback for any tool failures.
