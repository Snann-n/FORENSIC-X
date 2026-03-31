# ui/ai_sidebar.py
"""
The AISidebar provides a contextual AI assistant panel that can be
integrated into any tool window. It offers quick actions to analyze
tool output and a chat interface for more complex queries.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QFrame, QScrollArea
)
from PyQt6.QtCore import Qt
from ai.llm_integration import LLMOrchestrator # Use the Hybrid Orchestrator

class AISidebar(QWidget):
    """
    A QWidget that functions as an AI assistant sidebar.
    It includes action buttons and a chat interface to interact with the LLM.
    """
    def __init__(self, parent_tool_name="Active Tool", memory_manager=None, parent=None):
        super().__init__(parent)
        self.parent_tool_name = parent_tool_name
        self.setObjectName("aiSidebar")
        
        if memory_manager is None:
            # Fallback for testing or if no memory manager is explicitly passed
            from ai.memory_manager import MemoryManager
            self.memory_manager = MemoryManager()
        else:
            self.memory_manager = memory_manager
            
        self.llm_client = LLMOrchestrator(self.memory_manager) # Hybrid LLM

        self.build_ui()

    def build_ui(self):
        """Constructs the UI elements of the sidebar."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(10)

        # --- Title ---
        title = QLabel("AI Assistant")
        title.setObjectName("aiSidebarTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title)

        # --- Action Buttons ---
        actions_frame = QFrame()
        actions_frame.setObjectName("aiActionsFrame")
        actions_layout = QVBoxLayout(actions_frame)
        
        btn_explain = QPushButton("Explain Results")
        btn_summarize = QPushButton("Summarize Evidence")
        btn_report = QPushButton("Generate Report Section")
        btn_anomalies = QPushButton("Find Anomalies")

        btn_explain.clicked.connect(self.on_explain_clicked)
        btn_summarize.clicked.connect(self.on_summarize_clicked)
        btn_report.clicked.connect(self.on_report_clicked)
        btn_anomalies.clicked.connect(self.on_anomalies_clicked)

        actions_layout.addWidget(btn_explain)
        actions_layout.addWidget(btn_summarize)
        actions_layout.addWidget(btn_report)
        actions_layout.addWidget(btn_anomalies)
        main_layout.addWidget(actions_frame)

        # --- Chat Interface ---
        chat_frame = QFrame()
        chat_frame.setObjectName("aiChatFrame")
        chat_layout = QVBoxLayout(chat_frame)
        
        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)
        self.chat_history.setPlaceholderText("AI interaction history...")
        chat_layout.addWidget(self.chat_history)
        
        self.chat_input = QTextEdit()
        self.chat_input.setObjectName("aiChatInput")
        self.chat_input.setPlaceholderText("Ask a follow-up question...")
        self.chat_input.setFixedHeight(60)
        chat_layout.addWidget(self.chat_input)
        
        btn_send = QPushButton("Send to AI")
        btn_send.clicked.connect(self.on_send_clicked)
        chat_layout.addWidget(btn_send)
        
        main_layout.addWidget(chat_frame)

    def get_context_from_parent(self) -> str:
        """Retrieves text context from the parent tool window."""
        try:
            # Structure: BaseToolWindow -> CentralWidget -> Sidebar
            # This is a bit brittle, but works for the current architecture
            p = self.parent()
            while p:
                if hasattr(p, 'output_view'):
                    return p.output_view.toPlainText()
                p = p.parent()
            return ""
        except Exception:
            return ""

    def on_explain_clicked(self):
        context = self.get_context_from_parent()
        prompt = f"Explain this '{self.parent_tool_name}' output:\n{context}"
        self.send_prompt_to_llm(prompt)

    def on_summarize_clicked(self):
        context = self.get_context_from_parent()
        prompt = f"Summarize this '{self.parent_tool_name}' output:\n{context}"
        self.send_prompt_to_llm(prompt)

    def on_report_clicked(self):
        context = self.get_context_from_parent()
        prompt = f"Write a formal report paragraph for this '{self.parent_tool_name}' output:\n{context}"
        self.send_prompt_to_llm(prompt)

    def on_anomalies_clicked(self):
        context = self.get_context_from_parent()
        prompt = f"Identify anomalies in this '{self.parent_tool_name}' output:\n{context}"
        self.send_prompt_to_llm(prompt)

    def on_send_clicked(self):
        user_text = self.chat_input.toPlainText().strip()
        if not user_text: return
        context = self.get_context_from_parent()
        self.add_to_chat("You", user_text)
        self.chat_input.clear()
        prompt = f"Context from '{self.parent_tool_name}':\n{context}\n\nQuestion: {user_text}"
        self.send_prompt_to_llm(prompt)

    def send_prompt_to_llm(self, prompt: str):
        self.add_to_chat("AI", "<i>Thinking...</i>")
        try:
            response = self.llm_client.generate_conversational_reply(prompt)
            self.add_to_chat("AI", response)
        except Exception as e:
            self.add_to_chat("AI", f"<b>[ERROR]</b> {e}")
            
    def add_to_chat(self, sender: str, message: str):
        self.chat_history.append(f"<b>{sender}:</b> {message}<br>")
