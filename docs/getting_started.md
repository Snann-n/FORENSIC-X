# Getting Started with FORENSIC X Development

Welcome to the FORENSIC X Development Hub! This guide will help you get started with extending the capabilities of our forensic command center.

## Project Structure

FORENSIC X is built with modularity in mind. Key directories include:

- `ai/`: AI agent logic.
- `core/`: Core functionalities and utilities.
- `monitor/`: System monitoring services.
- `tools/`: Individual forensic tools.
- `ui/`: User interface components.

## Your First Tool

To create a new forensic tool:

1.  **Create a new Python file** in the `tools/` directory (e.g., `my_new_tool.py`).
2.  **Define `TOOL_NAME` and `run` function**:
    ```python
    TOOL_NAME = "My New Tool"

    def run(args: dict = None) -> str:
        # Your tool's logic here
        # 'args' will contain any parameters passed by the AI
        # Return a string with the results or an error message
        return f"Executing {TOOL_NAME} with args: {args}"
    ```
3.  **The `MainWindow` will automatically discover and load your tool** at startup if it follows this structure.

## Next Steps

Explore the other sections of this Development Hub to learn more about API integration, available SDKs, and coding style guidelines.