# ai/planner.py
import json
import os
import logging
from core.utils import get_project_root
from ai.llm_integration import LLMOrchestrator

class Planner:
    def __init__(self, memory_manager, knowledge_base_path="core/knowledge_base.json"):
        """
        Initializes the Planner by loading the knowledge base and the LLM Orchestrator.
        """
        self.memory_manager = memory_manager
        base_path = get_project_root()
        self.knowledge_base_path = os.path.join(base_path, knowledge_base_path)
        self.knowledge_base = {}
        self._load_knowledge_base()

        # Initialize the Hybrid LLM Orchestrator (Ollama + Gemini Cloud)
        self.llm_client = LLMOrchestrator(memory_manager=self.memory_manager)

    def _load_knowledge_base(self):
        """Loads the tool definitions from the knowledge base file."""
        try:
            with open(self.knowledge_base_path, 'r') as f:
                self.knowledge_base = json.load(f)
        except Exception as e:
            logging.error(f"Error loading knowledge base: {e}")
            self.knowledge_base = {"tools": {}}

    def create_plan(self, prompt: str) -> dict:
        """
        Determines the best tool and arguments using the LLM Orchestrator.
        """
        if not self.llm_client:
            return {"tool": None, "args": {}}
            
        return self.llm_client.generate_plan(prompt, self.knowledge_base)

    def generate_conversational_reply(self, prompt: str) -> str:
        """
        Generates a conversational reply using the LLM Orchestrator.
        """
        if not self.llm_client:
            return "AI OFFLINE: Forensic engines are functional, but conversational AI is unavailable."
        
        return self.llm_client.generate_conversational_reply(prompt)
