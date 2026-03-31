import logging
from typing import Dict, Any, List

from core.enums import AnalysisPhase
from core.insight_module import InsightModule

class PhaseController:
    """
    Manages the logic and prompts for each phase of the forensic investigation.
    This class is responsible for guiding the Lead AI (Commander) and specialist agents
    through the structured phases.
    """
    def __init__(self):
        self.phase_prompts = {
            AnalysisPhase.INTAKE: {
                "lead_ai_task": "Propose initial investigation plan, identify objectives, and outline preliminary tasks for specialist agents based on the problem statement and initial evidence summary. Your output should include a 'tasks_for_specialists' list if you are assigning tasks.",
                "specialist_tasks": {} # No direct specialist tasks in Intake, Lead AI delegates
            },
            AnalysisPhase.DATA_PREP: {
                "lead_ai_task": "Oversee data acquisition and preparation steps for the investigation. Your output should include a 'tasks_for_specialists' list if you are assigning tasks related to data preparation.",
                "specialist_tasks": { # These would be dynamically assigned by Lead AI, but this is a structural placeholder
                    "TECHNICIAN": "Outline data acquisition and preparation steps, ensuring data integrity and readiness for detailed analysis."
                }
            },
            AnalysisPhase.CORE_ANALYSIS: {
                "lead_ai_task": "Direct specialist agents to perform detailed analysis on the evidence. Your output should include a 'tasks_for_specialists' list with specific analysis tasks.",
                "specialist_tasks": { # These would be dynamically assigned by Lead AI, but this is a structural placeholder
                    "ANALYST": "Perform independent analysis on assigned artifacts, focusing on factual findings and anomalies.",
                    "TECHNICIAN": "Perform independent technical analysis on assigned systems/data, focusing on technical feasibility and validation.",
                    "PROFILER": "Perform independent behavioral analysis on assigned activity logs, focusing on TTPs and intent.",
                    "THREAT_INTELLIGENCE": "Perform independent threat intelligence correlation for assigned indicators.",
                    "LEGAL_COMPLIANCE": "Perform independent review for compliance and evidentiary risks on assigned data/processes."
                }
            },
            AnalysisPhase.CORRELATION: {
                "lead_ai_task": "Synthesize findings from all specialist agents, identify correlations, and explicitly flag any contradictions or discrepancies. Propose a unified narrative. Your output should include a 'identified_conflicts' list if any are found.",
                "specialist_tasks": {} # Specialist agents may be re-queried, but not new tasks in this phase directly
            },
            AnalysisPhase.SYNTHESIS: {
                "lead_ai_task": "Refine the unified narrative, merge validated findings, discard weak hypotheses, and prepare a concise summary of confirmed events for the final verdict phase.",
                "specialist_tasks": {}
            },
            AnalysisPhase.VERDICT: {
                "lead_ai_task": "Formulate the final conclusive verdict, clearly state key findings, identified risks, actionable recommendations, and assign an overall confidence score for the investigation. Your output must include 'final_verdict' and 'overall_confidence'.",
                "specialist_tasks": {}
            },
            AnalysisPhase.REPORTING: {
                "lead_ai_task": "Compile a comprehensive final report summarizing the entire investigation from objectives to verdict and recommendations, suitable for human review.",
                "specialist_tasks": {}
            }
        }

    def get_lead_ai_task_prompt(self, phase: AnalysisPhase, discussion_topic: str, shared_blackboard_context: str) -> str:
        """
        Generates the prompt for the Lead AI (Commander) for the current phase.
        """
        task_description = self.phase_prompts.get(phase, {}).get("lead_ai_task", "Orchestrate this phase of the investigation.")
        
        prompt = f"""
As the COMMANDER, you are leading the '{phase.value}' phase of the investigation '{discussion_topic}'.
Your primary task is to: {task_description}

---
Previous Insights from the Investigation:
{shared_blackboard_context}
---

Based on the above context and your role, provide your structured response.
"""
        return prompt.strip()

    def get_specialist_agent_task_prompt(self, agent_name: str, phase: AnalysisPhase, discussion_topic: str, shared_blackboard_context: str, specific_task_directive: str) -> str:
        """
        Generates a prompt for a specialist agent for a specific task within a phase.
        """
        task_description = self.phase_prompts.get(phase, {}).get("specialist_tasks", {}).get(agent_name, "Perform analysis based on your specialty.")
        
        # Override with specific_task_directive if provided by the Lead AI
        if specific_task_directive:
            task_description = specific_task_directive

        prompt = f"""
You are the {agent_name}. You are currently in the '{phase.value}' phase of the investigation '{discussion_topic}'.
Your specific task is: {task_description}

---
Current Investigation Context (from Shared Blackboard):
{shared_blackboard_context}
---

Based on the above context and your role, provide your structured response.
"""
        return prompt.strip()

    def get_phase_overview(self, phase: AnalysisPhase) -> str:
        """Returns a brief overview of what each phase entails."""
        return self.phase_prompts.get(phase, {}).get("lead_ai_task", "No specific task defined for this phase.")
