# ui/tool_window.py
from .base_tool_window import BaseToolWindow

class ToolWindow(BaseToolWindow):
    def __init__(self, tool_name, parent=None):
        super().__init__(tool_name, parent)
        # Any tool-specific UI elements can be added here in the future

