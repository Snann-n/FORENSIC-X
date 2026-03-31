# FORENSIC X API Reference

This section outlines the primary ways you can interact with the FORENSIC X analysis engine and integrate your custom tools.

## AI Agent Interaction

The AI agent in FORENSIC X can execute tools based on its understanding of your requests. Your tool's `run` function is its primary interface.

### `run(args: dict = None) -> str`

All tools are expected to implement a `run` function with the following signature:

-   `args` (dict, optional): A dictionary containing arguments passed by the AI to your tool. This allows the AI to provide context or specific parameters for your tool's operation.
-   **Returns** (str): A string containing the result of your tool's operation. This string will be displayed in the tool's dedicated window and potentially in the main chat. For errors, return a string prefixed with `[TOOL ERROR]`.

**Example:**

```python
# tools/example_tool.py
TOOL_NAME = "Example Tool"

def run(args: dict = None) -> str:
    if args and "target" in args:
        target = args["target"]
        return f"Successfully processed target: {target}"
    else:
        return "[TOOL ERROR] Missing 'target' argument."
```

## System Monitoring

You can integrate with existing system monitors (e.g., Registry, File System) or develop your own. Refer to the `monitor/` directory for examples.

## Reporting

Tools can leverage the reporting engine to generate structured reports.

### `core.reporting.generate_report(template_name: str, data: dict, output_path: str) -> str`

-   `template_name` (str): The name of the Jinja2 template (e.g., `"usb_history_report.html"`).
-   `data` (dict): A dictionary of data to pass to the template.
-   `output_path` (str): The full path including filename where the report should be saved.
-   **Returns** (str): The path to the generated report on success, or an error message.