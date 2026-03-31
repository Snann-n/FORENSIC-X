import json
import logging
import re
from typing import Dict, Any, List, Optional

from ai.planner import Planner # Assuming Planner is still used for LLM interaction
from ai.memory_manager import MemoryManager # Agents need their own isolated memory for context management
from core.enums import AnalysisPhase, InsightTag, ConfidenceLevel
from core.insight_module import InsightModule # To encapsulate structured output

class BaseAgent:
    """
    Base class for all specialized AI agents in the Forensic AI Operations Center.
    Ensures statelessness, minimal context, and structured output.
    """
    name: str
    role: str
    persona_string: str
    output_format_guidelines: str
    responsibilities: List[str]
    max_tokens: int # Max output tokens for this agent (LLM specific)
    
    # Initialize with a placeholder persona for BaseAgent, concrete agents will override
    DEFAULT_PERSONA_STRING = "You are a specialized AI agent in a forensic investigation."
    DEFAULT_OUTPUT_GUIDELINES = """Your response MUST be a structured Markdown string with the following sections:

### [AGENT NAME]

**Findings**
• Bullet point 1: Specific detail.
• Bullet point 2: Another specific detail.

**Evidence Referenced**
• Tool: [Tool Name], Output ID: [ID], Timestamp: [ISO_FORMAT]
• Log: [Log Source], Entry ID: [ID], Timestamp: [ISO_FORMAT]
• File: [Path/Hash], Offset: [Byte Offset]

**Assessment**
• Concise conclusion directly derived from findings and evidence. (1-2 sentences).

**Confidence**
• Float between 0.0 - 1.0 (e.g., 0.85)
"""

    def __init__(self, name: str, role: str, persona_string: str, output_format_guidelines: str, responsibilities: List[str], max_tokens: int = 2048):
        self.name = name
        self.role = role
        self.persona_string = persona_string
        self.output_format_guidelines = output_format_guidelines
        self.responsibilities = responsibilities
        self.max_tokens = max_tokens
        
        # Each agent maintains its own isolated memory manager (stateless per call, but stores its own past for "context" if needed)
        # However, for Conference Room, context will be provided externally.
        self.memory = MemoryManager(system_message=self.persona_string)
        self.planner = Planner(memory_manager=self.memory) # Reuse Planner for LLM calls

    def build_prompt(self, context: str, current_task: str) -> str:
        """
        Constructs the full prompt for the LLM based on its persona, current task, and context.
        """
        prompt = f"""
{self.persona_string}

Your current role in the investigation is: {self.role}
Your strict responsibilities include: {', '.join(self.responsibilities)}

---
Current Investigation Context (from Shared Blackboard):
{context}
---

Your current specific task is: {current_task}

{self.output_format_guidelines}

Provide your response according to the guidelines. Do NOT include any conversational filler or preambles.
"""
        return prompt.strip()

    def run(self, context: str, current_task: str, current_phase: AnalysisPhase) -> InsightModule:
        """
        Executes the agent's task by querying the LLM and parsing its structured output.
        """
        full_prompt = self.build_prompt(context, current_task)
        logging.debug(f"Agent {self.name} received task: {current_task[:100]}...")
        logging.debug(f"Agent {self.name} full prompt length: {len(full_prompt)}")

        # For specialist agents, we want a conversational reply, but enforce the structured output
        raw_response = self.planner.generate_conversational_reply(full_prompt, self.output_format_guidelines)
        
        # Attempt to parse the structured Markdown output
        parsed_content = self._parse_structured_markdown(raw_response)
        
        # Extract confidence if present, default otherwise
        confidence_str = parsed_content.get("confidence", "0.0")
        try:
            confidence = float(confidence_str)
        except ValueError:
            confidence = 0.0 # Default if parsing fails
        
        tags_raw = parsed_content.get("tags", "") # Assuming tags are extracted as a string, e.g., "EVIDENCE, FACT"
        tags = [t.strip().upper() for t in tags_raw.split(',') if t.strip()] if tags_raw else []

        # Create and return an InsightModule
        insight = InsightModule(
            agent_name=self.name,
            phase=current_phase.value,
            raw_llm_output=raw_response,
            parsed_content=parsed_content,
            confidence=str(confidence), # Store as string to match Enum, or convert InsightModule to float
            tags=tags
        )
        return insight

    def _parse_structured_markdown(self, markdown_text: str) -> Dict[str, Any]:
        """
        Parses the structured Markdown output into a dictionary.
        This is a critical step to extract structured data from the LLM's response.
        """
        parsed = {}
        # Ensure regex is not too greedy and handles missing sections
        
        # Extract Agent Name from the first header (e.g., ### COMMANDER)
        agent_name_match = re.search(r'###\s*(.+)', markdown_text)
        if agent_name_match:
            parsed['agent_output_header'] = agent_name_match.group(1).strip()
        
        # Extract Findings
        findings_match = re.search(r'\*\*Findings\*\*\s*\n(.*?)(?=\n\*\*Evidence Referenced\*\*|\n\*\*Assessment\*\*|\n\*\*Confidence\*\*|\Z)', markdown_text, re.DOTALL)
        if findings_match:
            parsed['findings'] = [line.strip('• ').strip() for line in findings_match.group(1).split('\n') if line.strip().startswith('•')]
        else:
            parsed['findings'] = []

        # Extract Evidence Referenced
        evidence_match = re.search(r'\*\*Evidence Referenced\*\*\s*\n(.*?)(?=\n\*\*Assessment\*\*|\n\*\*Confidence\*\*|\Z)', markdown_text, re.DOTALL)
        if evidence_match:
            parsed['evidence_referenced'] = [line.strip('• ').strip() for line in evidence_match.group(1).split('\n') if line.strip().startswith('•')]
        else:
            parsed['evidence_referenced'] = []

        # Extract Assessment
        assessment_match = re.search(r'\*\*Assessment\*\*\s*\n(.*?)(?=\n\*\*Confidence\*\*|\Z)', markdown_text, re.DOTALL)
        if assessment_match:
            parsed['assessment'] = assessment_match.group(1).strip()
        else:
            parsed['assessment'] = ""

        # Extract Confidence
        confidence_match = re.search(r'\*\*Confidence\*\*\s*\n([0-9.]+)', markdown_text)
        if confidence_match:
            parsed['confidence'] = confidence_match.group(1).strip()
        else:
            parsed['confidence'] = ConfidenceLevel.UNKNOWN.value # Default if not found

        # Extract Tags (if any are explicitly mentioned or infer from content)
        # For structured Markdown, tags might be part of the Assessment or Findings, requiring NLP to extract.
        # For now, let's keep it simple and assume the InsightModule constructor will populate tags based on parsed content or a default.
        # However, the user-defined schema has no explicit "Tags" section, so InsightModule should use its own logic or agent config.
        # Let's add a default tag based on agent type if the LLM doesn't provide.
        # This will be handled in ConferenceManagerWorker
        
        return parsed
