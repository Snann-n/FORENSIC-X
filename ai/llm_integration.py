# ai/llm_integration.py
import json
import httpx
import re
import logging
from core.utils import load_config

logger = logging.getLogger(__name__)

class LLMOrchestrator:
    def __init__(self, memory_manager):
        """
        Initializes the Hybrid LLM Orchestrator.
        Primary: local Ollama. Secondary: Groq Cloud (Llama 3.1).
        """
        try:
            config = load_config()
            ollama_cfg = config.get("ollama_config", {})
            self.groq_api_key = config.get("api_keys", {}).get("groq", "")
        except Exception:
            ollama_cfg = {}
            self.groq_api_key = ""
        
        self.memory_manager = memory_manager
        
        # Ollama Settings
        self.ollama_host = ollama_cfg.get("host", "http://localhost:11434")
        self.ollama_model = ollama_cfg.get("conversational_model", "llama2")
        self.ollama_is_healthy = False
        
        # Groq Cloud Settings (OpenAI Compatible)
        self.groq_model = "llama-3.1-8b-instant"
        self.groq_endpoint = "https://api.groq.com/openai/v1/chat/completions"

        self._check_ollama_health()

    def _check_ollama_health(self):
        """Performs a startup health check on the local Ollama server."""
        try:
            tags_url = f"{self.ollama_host}/api/tags"
            response = httpx.get(tags_url, timeout=2) 
            if response.status_code == 200:
                self.ollama_is_healthy = True
                logger.info(f"Ollama server is reachable at {self.ollama_host}.")
            else:
                self.ollama_is_healthy = False
        except Exception:
            self.ollama_is_healthy = False
            logger.warning("Ollama offline. Falling back to Groq Cloud (Llama 3.1).")

    def generate_plan(self, prompt: str, knowledge_base: dict) -> dict:
        """
        Uses the LLM to determine if the user request requires a forensic tool.
        """
        if not self.ollama_is_healthy and not self.groq_api_key:
            return {"tool": None, "args": {}}

        # COMPRESSION: Handle both nested and flat structures
        compressed_kb = {}
        tools_dict = knowledge_base.get("tools", knowledge_base)
        
        for tool_name, info in tools_dict.items():
            if isinstance(info, dict):
                desc = info.get("description", str(info))[:100]
            else:
                desc = str(info)[:100]
            compressed_kb[tool_name] = desc

        system_instruction = (
            "You are a Forensic Tool Dispatcher.\n"
            "Analyze the user request and select the BEST tool from the list below.\n\n"
            "Tools:\n" + json.dumps(compressed_kb) + "\n\n"
            "RULES:\n"
            "1. Only select a tool if the user asks to 'run', 'check', 'scan', 'analyze', or 'investigate'.\n"
            "2. Respond ONLY with a valid JSON: {\"tool\": \"Exact Tool Name\", \"args\": {}}.\n"
            "3. If no tool is needed, respond: {\"tool\": null, \"args\": {}}."
        )

        try:
            if self.ollama_is_healthy:
                payload = {"model": self.ollama_model, "prompt": f"{system_instruction}\n\nUser: {prompt}", "stream": False, "format": "json"}
                response = httpx.post(f"{self.ollama_host}/api/generate", json=payload, timeout=30)
                return json.loads(response.json()['response'])
            else:
                headers = {"Authorization": f"Bearer {self.groq_api_key}", "Content-Type": "application/json"}
                payload = {
                    "model": self.groq_model,
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": f"Request: {prompt}"}
                    ],
                    "response_format": {"type": "json_object"},
                    "temperature": 0.0
                }
                response = httpx.post(self.groq_endpoint, headers=headers, json=payload, timeout=30)
                return json.loads(response.json()['choices'][0]['message']['content'])
        except Exception as e:
            logger.error(f"Planning Error: {e}")
            return {"tool": None, "args": {}}

    def generate_conversational_reply(self, prompt: str) -> str:
        """Generates a reply, prioritizing local Ollama and falling back to Groq Cloud."""
        if self.ollama_is_healthy:
            return self._generate_ollama_reply(prompt)
        elif self.groq_api_key:
            return self._generate_groq_reply(prompt)
        else:
            return "AI OFFLINE: Local server and Groq Cloud key are missing or unreachable."

    def _generate_ollama_reply(self, prompt: str) -> str:
        context_prompt = self.memory_manager.get_contextual_prompt()
        system_instruction = f"You are a Forensic AI.\n\nContext:\n{context_prompt}\n\nUser: {prompt}"
        try:
            payload = {"model": self.ollama_model, "prompt": system_instruction, "stream": False}
            response = httpx.post(f"{self.ollama_host}/api/generate", json=payload, timeout=60)
            return response.json().get("response", "Error in local AI.")
        except Exception:
            self.ollama_is_healthy = False 
            return self._generate_groq_reply(prompt)

    def _generate_groq_reply(self, prompt: str) -> str:
        """Calls Groq Cloud with aggressive context truncation for TPM safety."""
        context_prompt = self.memory_manager.get_contextual_prompt(max_messages=2)
        headers = {"Authorization": f"Bearer {self.groq_api_key}", "Content-Type": "application/json"}
        payload = {
            "model": self.groq_model,
            "messages": [
                {"role": "system", "content": "You are 'FORENSIC X', a Tier-4 Digital Forensics AI. Tactical & factual."},
                {"role": "user", "content": f"History:\n{context_prompt}\n\nInquiry: {prompt}"}
            ],
            "temperature": 0.2,
            "max_tokens": 512
        }
        try:
            response = httpx.post(self.groq_endpoint, headers=headers, json=payload, timeout=30)
            if response.status_code != 200:
                return f"GROQ ERROR {response.status_code}: {response.json().get('error', {}).get('message')}"
            return response.json()['choices'][0]['message']['content'].strip()
        except Exception as e:
            return f"GROQ ERROR: {str(e)}"
