# ai/memory_manager.py
import re
import json
import os
from collections import deque
from datetime import datetime
from core.utils import get_project_root

class MemoryManager:
    def __init__(self, system_message: str = None, max_history_size=10, max_entities=5):
        """
        Initializes the MemoryManager.

        Args:
            system_message: The system prompt that defines the agent's role.
            max_history_size: The maximum number of conversation turns to keep in history.
            max_entities: The maximum number of recent file paths to remember.
        """
        self.system_message = system_message
        self.history = deque(maxlen=max_history_size)
        self.recent_entities = {
            "file_path": deque(maxlen=max_entities)
        }
        self.conversations_dir = os.path.join(get_project_root(), "conversations")
        os.makedirs(self.conversations_dir, exist_ok=True)

    def add_message(self, role: str, content: str):
        """
        Adds a message to the conversation history and extracts entities.
        
        Args:
            role: 'user' or 'assistant'.
            content: The text of the message.
        """
        self.history.append({"role": role, "content": content})
        if role == 'user':
            self._extract_entities(content)

    def get_history(self) -> list:
        """Returns the recent conversation history as a list."""
        return list(self.history)

    def get_contextual_prompt(self, max_messages: int = None) -> str:
        """
        Constructs a string of the system message and recent conversation history 
        to provide context to the LLM.

        Args:
            max_messages: Optional. The maximum number of recent conversation messages
                          to include in the context. If None, all messages are included.
        """
        context_str = ""
        if self.system_message:
            context_str += f"{self.system_message}\n\n"

        if not self.history:
            if not self.system_message:
                return "No system message or recent conversation history."
            return context_str.strip()
        
        # Get a limited view of the history if max_messages is provided
        history_to_include = list(self.history)
        if max_messages is not None and len(history_to_include) > max_messages:
            history_to_include = history_to_include[-max_messages:]
            
        context_str += "Recent conversation history (for context):\n"
        for message in history_to_include:
            context_str += f"- {message['role'].capitalize()}: {message['content']}\n"
        
        last_file = self.get_last_entity('file_path')
        if last_file:
            context_str += f"\nThe last mentioned file was: {last_file}\n"
            
        return context_str.strip()

    def _extract_entities(self, text: str):
        """
        Extracts key entities (like file paths) from the text and stores them.
        """
        # We can reuse the robust file path regex from the planner
        file_path = self._find_file_path(text)
        if file_path:
            if file_path not in self.recent_entities["file_path"]:
                self.recent_entities["file_path"].append(file_path)
            print(f"[MemoryManager] Remembered file path: {file_path}") # Debug print

    def get_last_entity(self, entity_type: str) -> str | None:
        """
        Retrieves the most recently remembered entity of a given type.

        Args:
            entity_type: The type of entity to retrieve (e.g., "file_path").
        
        Returns:
            The most recent entity string, or None if not found.
        """
        if self.recent_entities.get(entity_type):
            return self.recent_entities[entity_type][-1] # Get the last item
        return None

    def clear_runtime_memory(self):
        """
        Clears the current conversation history (runtime memory) and all remembered entities.
        Does NOT affect saved conversations on disk.
        """
        self.history.clear()
        for entity_type in self.recent_entities:
            self.recent_entities[entity_type].clear()
        print("[MemoryManager] Runtime conversation history and entities cleared.")

    def save_conversation(self, conversation_id: str = None):
        """
        Saves the current conversation history to a timestamped JSON file.
        
        Args:
            conversation_id: Optional. A unique identifier for the conversation.
                             If None, a timestamp is used.
        """
        if not self.history:
            print("[MemoryManager] No conversation to save.")
            return

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"{conversation_id}_{timestamp}.json" if conversation_id else f"conversation_{timestamp}.json"
        file_path = os.path.join(self.conversations_dir, filename)

        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "timestamp": timestamp,
                    "messages": list(self.history),
                    "system_message": self.system_message
                }, f, indent=2, ensure_ascii=False)
            print(f"[MemoryManager] Conversation saved to {file_path}")
            return file_path
        except Exception as e:
            print(f"[MemoryManager] Error saving conversation to {file_path}: {e}")
            return None

    def load_conversation(self, file_path: str) -> dict | None:
        """
        Loads a conversation from a JSON file.
        
        Args:
            file_path: The full path to the conversation JSON file.

        Returns:
            A dictionary containing the loaded conversation, or None if an error occurs.
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                conversation_data = json.load(f)
            print(f"[MemoryManager] Conversation loaded from {file_path}")
            return conversation_data
        except FileNotFoundError:
            print(f"[MemoryManager] Conversation file not found: {file_path}")
            return None
        except json.JSONDecodeError as e:
            print(f"[MemoryManager] Error decoding conversation JSON from {file_path}: {e}")
            return None
        except Exception as e:
            print(f"[MemoryManager] An unexpected error occurred loading conversation from {file_path}: {e}")
            return None

    def _find_file_path(self, text: str) -> str | None:
        """
        Finds the best file path match in the text.
        This is a helper copied from the planner's logic for entity extraction consistency.
        """
        patterns = [
            r'"[a-zA-Z]:\\(?:[^\\/:*?"<>|\r\n]+\\)*[^\\/:*?"<>|\r\n]*\.\w+"',
            r'[a-zA-Z]:\\(?:[^\\/:*?"<>|\r\n]+\\)*[^\\/:*?"<>|\r\n]*\.\w+',
            r'\\\\\w+\\(?:[^\\/:*?"<>|\r\n]+\\)*[^\\/:*?"<>|\r\n]*\.\w+',
            r'"\b[\w.-]+\.\w+\b"',
            r'\b[\w.-]+\.\w+\b'
        ]
        matches = []
        for pattern in patterns:
            found = re.findall(pattern, text)
            if found:
                matches.extend(found)
        if not matches:
            return None
        best_match = max(matches, key=len)
        return best_match.strip('"')