import sys
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QListWidget,
    QPushButton, QLineEdit, QTextEdit, QFrame, QSplitter, QListWidgetItem,
    QMessageBox # Added for potential error messages
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QObject # Added QObject and pyqtSignal for communication
from PyQt6.QtGui import QIcon, QFont

class AdvancedToolLauncherWindow(QMainWindow):
    # Signal to request tool launch from MainWindow
    tool_launch_requested = pyqtSignal(str) 

    def __init__(self, tool_configs: dict, parent=None):
        super().__init__(parent)
        self.tool_configs = tool_configs # Store the external tool configurations
        self.setWindowTitle("FORENSIC X - Advanced Tool Launcher")
        self.setGeometry(200, 200, 1200, 700)
        self.setObjectName("ToolLauncherWindow")

        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)

        self.build_ui()
        self.load_categories() # Load categories instead of flat list

    def build_ui(self):
        main_layout = QVBoxLayout(self.main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Search Bar
        search_bar_frame = QFrame()
        search_bar_frame.setObjectName("searchBarFrame")
        search_bar_layout = QHBoxLayout(search_bar_frame)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search for tools...")
        self.search_input.setObjectName("toolSearchInput")
        self.search_input.textChanged.connect(self.filter_tools)
        search_bar_layout.addWidget(self.search_input)
        main_layout.addWidget(search_bar_frame)

        # 3-Panel Splitter (Categories, Tools, and Details)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)
        main_layout.addWidget(splitter)

        # Left Panel: Categories
        self.categories_list = QListWidget()
        self.categories_list.setObjectName("categoryList")
        self.categories_list.itemClicked.connect(self.on_category_selected)
        splitter.addWidget(self.categories_list)

        # Middle Panel: Tools
        self.tools_list = QListWidget()
        self.tools_list.setObjectName("toolList")
        self.tools_list.itemClicked.connect(self.on_tool_selected)
        splitter.addWidget(self.tools_list)

        # Right Panel: Details
        details_panel = QFrame()
        details_panel.setObjectName("detailsPanel")
        details_layout = QVBoxLayout(details_panel)
        details_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.tool_icon = QLabel()
        self.tool_icon.setObjectName("toolIcon")
        self.tool_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.tool_icon.setFixedSize(128, 128)
        details_layout.addWidget(self.tool_icon, alignment=Qt.AlignmentFlag.AlignHCenter)

        self.tool_title = QLabel("Select a Tool")
        self.tool_title.setObjectName("toolTitle")
        self.tool_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        details_layout.addWidget(self.tool_title)

        self.tool_description = QTextEdit()
        self.tool_description.setObjectName("toolDescription")
        self.tool_description.setReadOnly(True)
        details_layout.addWidget(self.tool_description)

        self.tags_label = QLabel("Tags:")
        self.tags_label.setObjectName("tagsLabel")
        details_layout.addWidget(self.tags_label)

        self.tags_container = QWidget()
        self.tags_layout = QHBoxLayout(self.tags_container)
        self.tags_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        details_layout.addWidget(self.tags_container)

        self.launch_button = QPushButton("Launch Tool")
        self.launch_button.setObjectName("launchButton")
        self.launch_button.setEnabled(False)
        self.launch_button.clicked.connect(self.launch_selected_tool)
        details_layout.addWidget(self.launch_button)

        splitter.addWidget(details_panel)

        splitter.setSizes([200, 300, 400]) # Reinstated 3-panel sizes

    def load_categories(self):
        """Populates the categories list from self.tool_configs keys."""
        self.categories_list.clear()
        self.tools_list.clear()
        self.clear_details()
        for category_name in sorted(self.tool_configs.keys()):
            item = QListWidgetItem(category_name)
            item.setIcon(QIcon("assets/icons/dev_hub.svg")) # Placeholder icon for categories
            self.categories_list.addItem(item)
        
        # Select the first category by default
        if self.categories_list.count() > 0:
            self.categories_list.setCurrentRow(0)
            self.on_category_selected(self.categories_list.item(0))

    def on_category_selected(self, item):
        """Handles category selection and populates the tools list for that category."""
        category_name = item.text()
        self.tools_list.clear()
        self.clear_details()

        tools_in_category = self.tool_configs.get(category_name, {})
        for tool_name in sorted(tools_in_category.keys()):
            tool_data = tools_in_category[tool_name]
            tool_item = QListWidgetItem(tool_name)
            # Use specific icon if available, otherwise generic
            tool_item.setIcon(QIcon(tool_data.get("icon", "assets/icons/dev_hub.svg")))
            # Store category and tool name as UserRole data for filtering and launch
            tool_item.setData(Qt.ItemDataRole.UserRole, (category_name, tool_name))
            self.tools_list.addItem(tool_item)

    def on_tool_selected(self, item):
        """Handles tool selection and populates the details panel."""
        user_data = item.data(Qt.ItemDataRole.UserRole)
        if user_data:
            category_name, tool_name = user_data
        else: # Fallback for non-filtered list where UserRole might not be set (e.g., initial load)
            tool_name = item.text()
            # Try to infer category if needed, or iterate all categories to find it.
            # For now, let's assume if user_data is None, it's from a category_selected list
            # and we can get category from self.categories_list.currentItem().text()
            if self.categories_list.currentItem():
                category_name = self.categories_list.currentItem().text()
            else:
                category_name = None # Should not happen if a category is always selected first

        tool_data = {}
        if category_name and tool_name:
            tool_data = self.tool_configs.get(category_name, {}).get(tool_name, {})
        elif tool_name: # For search results without explicit category in UserRole for now
            # This logic needs refinement if search results don't carry category info
            # For simplicity, search will populate tool_name directly, requiring lookup
            found = False
            for cat, tools in self.tool_configs.items():
                if tool_name in tools:
                    tool_data = tools[tool_name]
                    category_name = cat
                    found = True
                    break
            if not found:
                self.clear_details()
                self.tool_title.setText(f"{tool_name} (Details Not Found)")
                return

        if not tool_data:
            self.clear_details()
            return

        self.tool_title.setText(tool_name)
        # Assuming icons are directly in assets/icons or a similar path
        icon_path = tool_data.get("icon", "assets/icons/dev_hub.svg")
        self.tool_icon.setPixmap(QIcon(icon_path).pixmap(QSize(128, 128)))
        self.tool_description.setText(tool_data.get("description", "No description available."))
        
        # Clear old tags
        for i in reversed(range(self.tags_layout.count())):
            widget = self.tags_layout.itemAt(i).widget()
            if widget is not None:
                widget.setParent(None)
            
        # Add new tags
        tags = tool_data.get("tags", [])
        if tags:
            self.tags_label.show()
            for tag in tags:
                tag_label = QLabel(tag)
                tag_label.setObjectName("toolTag")
                self.tags_layout.addWidget(tag_label)
        else:
            self.tags_label.hide()


        self.launch_button.setEnabled(True)
        self.launch_button.setText(f"Launch {tool_name}")

    def filter_tools(self, text):
        """Filters tools across all categories based on search text."""
        search_text = text.lower()
        self.tools_list.clear()
        self.clear_details()
        self.categories_list.clearSelection() # Clear category selection during search

        if not search_text:
            self.load_categories() # Reload all categories if search is empty
            return

        found_tools_count = 0
        for category_name, tools_in_category in self.tool_configs.items():
            for tool_name, tool_data in tools_in_category.items():
                tool_description = tool_data.get("description", "").lower()
                tags_str = " ".join(tool_data.get("tags", [])).lower()
                
                if search_text in tool_name.lower() or \
                   search_text in tool_description or \
                   search_text in tags_str:
                    tool_item = QListWidgetItem(tool_name)
                    tool_item.setIcon(QIcon(tool_data.get("icon", "assets/icons/dev_hub.svg")))
                    # Store both category and tool name for proper selection/launch
                    tool_item.setData(Qt.ItemDataRole.UserRole, (category_name, tool_name))
                    self.tools_list.addItem(tool_item)
                    found_tools_count += 1
        
        if found_tools_count == 0:
            # Display a message if no tools are found
            no_results_item = QListWidgetItem("No tools found matching your search.")
            no_results_item.setFlags(no_results_item.flags() & ~Qt.ItemFlag.ItemIsEnabled) # Make it unselectable
            self.tools_list.addItem(no_results_item)


    def launch_selected_tool(self):
        """
        Emits a signal to the main window to launch the selected tool.
        """
        current_item = self.tools_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Launch Error", "Please select a tool to launch.")
            return
            
        user_data = current_item.data(Qt.ItemDataRole.UserRole)
        if user_data:
            category_name, tool_name = user_data
        else:
            tool_name = current_item.text()
            # Attempt to find the tool's category if user_data is missing (e.g., direct search result)
            found = False
            for cat, tools in self.tool_configs.items():
                if tool_name in tools:
                    category_name = cat
                    found = True
                    break
            if not found:
                QMessageBox.critical(self, "Launch Error", f"Could not find configuration for tool '{tool_name}'.")
                return


        # Emit signal to parent (MainWindow) to handle actual tool execution
        self.tool_launch_requested.emit(tool_name)
        self.close() # Close the launcher after sending the request

    def clear_details(self):
        """Resets the details panel to its default state."""
        self.tool_title.setText("Select a Tool")
        self.tool_icon.clear()
        self.tool_description.clear()
        self.launch_button.setEnabled(False)
        self.launch_button.setText("Launch Tool")
        for i in reversed(range(self.tags_layout.count())):
            widget = self.tags_layout.itemAt(i).widget()
            if widget is not None:
                widget.setParent(None)
        self.tags_label.hide() # Hide tags label when no tags are displayed

def main():
    """Main function for standalone testing."""
    import sys
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv)

    # Apply a basic style for testing
    app.setStyleSheet("""
        #ToolLauncherWindow {
            background-color: #050505;
            color: #ffb86b;
            font-family: "Orbitron", sans-serif;
        }
        QSplitter::handle {
            background-color: #ffb86b;
        }
        #searchBarFrame {
            background-color: #0A0A0A;
            border-bottom: 1px solid #0f3d73;
        }
        QLineEdit {
            background-color: #0d0d0d;
            border: 1px solid #134074;
            padding: 6px;
            color: #bcdfff;
        }
        QListWidget {
            background-color: #0A0A0A;
            border: none;
            font-size: 14px;
        }
        QListWidget::item {
            padding: 10px;
            border-bottom: 1px solid #0f3d73;
        }
        QListWidget::item:selected {
            background-color: #134074;
            color: #ffc98b;
        }
        #detailsPanel {
            background-color: #0A0A0A;
        }
        #toolTitle {
            font-size: 24px;
            font-weight: bold;
            color: #4ea8de;
            padding: 10px;
        }
        #toolDescription {
            background-color: #050505;
            border: 1px solid #0f3d73;
            color: #bcdfff;
            font-size: 14px;
        }
        #tagsLabel {
            font-weight: bold;
            color: #b8d7ff;
            margin-top: 10px;
        }
        #toolTag {
            background-color: #1a2b3c;
            color: #b8d7ff;
            padding: 3px 6px;
            border-radius: 4px;
            margin-right: 5px;
        }
        #launchButton {
            background: #0d1b2a;
            border: 1px solid #134074;
            padding: 12px;
            color: #b8d7ff;
            font-size: 16px;
            font-weight: bold;
        }
        #launchButton:hover {
            background: #11294d;
        }
        #launchButton:disabled {
            background-color: #1a1a1a;
            color: #555;
            border-color: #333;
        }
    """)

    # Example categorized tool_configs for standalone testing
    test_tool_configs = {
        "Category A": {
            "Tool Alpha": {"type": "generic_tool", "description": "Description A1", "tags": ["tagA", "tagB"]},
            "Tool Beta": {"type": "custom_window", "description": "Description A2", "tags": ["tagC"]},
        },
        "Category B": {
            "Tool Gamma": {"type": "method_call", "description": "Description B1", "tags": ["tagD", "tagE"]},
        }
    }
    window = AdvancedToolLauncherWindow(test_tool_configs)
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()