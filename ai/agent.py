# ai/agent.py
import json
import re # Needed for end_session for sanitizing
import logging
from datetime import datetime
from .planner import Planner
from .memory_manager import MemoryManager

class Agent:
    def __init__(self, persona: str = None, name: str = "Chat_Agent"):
        """
        Initializes an Agent with a specific persona (system prompt).

        Args:
            persona (str, optional): The system message that defines the agent's role. 
                                     Defaults to None, which uses the default system prompt.
            name (str, optional): The name of the agent. Defaults to "Chat_Agent".
        """
        self.name = name
        self.persona_name = name # Generic name for main chat agent
        self.memory = MemoryManager(system_message=persona)
        self.planner = Planner(memory_manager=self.memory) # Pass the memory manager to the planner
        self.knowledge_base = self.planner.knowledge_base # Get kb reference from planner
        self.confirmation_pending = False
        self.pending_command = None
        self.memory.clear_runtime_memory() # Ensure a fresh start for runtime memory

    def end_session(self):
        """
        Saves the current conversation to disk and then clears the runtime memory.
        """
        if self.memory.get_history(): # Only save if there's actual conversation
            # Use a generic name for the conversation ID
            conversation_id = f"{self.persona_name}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            self.memory.save_conversation(conversation_id=conversation_id)
        self.memory.clear_runtime_memory()
        print(f"[Agent] Session ended and memory cleared for persona: {self.persona_name}...")

    def ask(self, prompt: str) -> dict:
        """
        Processes a prompt and returns a structured response for the UI.

        Args:
            prompt: The user's natural language request.

        Returns:
            A dictionary with 'type' ('reply' or 'tool') and 'data'.
            - For 'reply': {'type': 'reply', 'data': 'The AI's text response.'}
            - For 'tool': {'type': 'tool', 'data': {'name': 'ToolName', 'args': {}}}
        """
        self.memory.add_message("user", prompt)

        # Bypass planner for simple greetings and common conversational phrases to ensure concise response
        if prompt.lower() in ["hello", "hi", "hey", "greetings", "how are you", "what are you", "who are you", "tell me about yourself"]:
            if prompt.lower() in ["hello", "hi", "hey", "greetings"]:
                reply_text = "Greetings, Agent. How may I assist you with your forensic investigation?"
            else:
                reply_text = "I am the FORENSIC AGENT AI, designed to assist you with digital forensic investigations. How can I help with your current inquiry?"
            self.memory.add_message("assistant", reply_text)
            return {"type": "reply", "data": reply_text}

        # Let the planner decide if a tool should be used or if it's a conversation
        plan = self.planner.create_plan(prompt)
        logging.info(f"Planner returned plan: {plan}")
        
        tool_name = plan.get("tool")
        
        if tool_name:
            # The planner decided a tool is appropriate.
            args = plan.get("args", {})
            response_data = {"name": tool_name, "args": args}
            
            # Log the intended action for the assistant's memory
            log_message = f"Executing tool '{tool_name}' with arguments: {args}"
            self.memory.add_message("assistant", log_message)
            
            return {"type": "tool", "data": response_data}
        else:
            # The planner decided it's a conversational reply.
            reply_text = self.planner.generate_conversational_reply(prompt)
            self.memory.add_message("assistant", reply_text)
            return {"type": "reply", "data": reply_text}