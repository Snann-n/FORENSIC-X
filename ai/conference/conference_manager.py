import logging
import json
import os
import re # Needed for parsing Commander insights
from datetime import datetime
from typing import List, Dict, Any, Optional

from PyQt6.QtCore import QObject, pyqtSignal, QThread, QTimer

from ai.agent import Agent # Assuming ai.agent.Agent is the BaseAgent or a generic Agent
# from core.ai_personas import PERSONAS_CONFIG # Removed, as personas are managed by Agent itself
from core.insight_module import InsightModule
from core.enums import AnalysisPhase, InsightTag, ConfidenceLevel
from core.utils import get_project_root
from ai.conference.phase_controller import PhaseController # Added PhaseController import

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s')

class ConferenceManagerWorker(QThread):
    """
    Worker thread to run a single agent's task without blocking the UI.
    It dispatches a prompt to an agent and parses the structured response into an InsightModule.
    """
    insight_generated = pyqtSignal(InsightModule)
    error_occurred = pyqtSignal(str, str) # agent_name, error_message
    agent_thinking = pyqtSignal(str) # agent_name

    def __init__(self, agent: Agent, prompt: str, current_phase: AnalysisPhase, parent=None):
        super().__init__(parent)
        self.agent = agent
        self.prompt = prompt
        self.current_phase = current_phase

    def run(self):
        try:
            self.agent_thinking.emit(self.agent.name) # Use agent.name from new BaseAgent
            # The agent's ask method now includes output_format_guidelines in its system prompt
            raw_response = self.agent.ask(self.prompt)
            
            # Attempt to parse the response into the expected InsightModule format
            # Agents are instructed to respond in JSON according to their output_format_guidelines
            try:
                # Commander is expected to output JSON for orchestration, others Structured Markdown
                if self.agent.name == "Commander":
                    parsed_content = json.loads(raw_response)
                    tags = parsed_content.pop("tags", []) if "tags" in parsed_content else []
                    confidence = parsed_content.pop("confidence", ConfidenceLevel.MEDIUM.value) if "confidence" in parsed_content else ConfidenceLevel.MEDIUM.value
                else: # Specialist agents expected to output structured Markdown
                    parsed_content = self.agent._parse_structured_markdown(raw_response) # Delegate parsing to agent
                    
                    # Extract confidence and tags from parsed_content if agent parsing doesn't set them directly
                    confidence = parsed_content.pop("confidence", ConfidenceLevel.MEDIUM.value)
                    tags = parsed_content.pop("tags", [])

                insight = InsightModule(
                    agent_name=self.agent.name, # Use agent.name from BaseAgent
                    phase=self.current_phase.value,
                    raw_llm_output=raw_response,
                    parsed_content=parsed_content,
                    confidence=confidence, # Keep as string/Enum, InsightModule expects str
                    tags=tags
                )
                self.insight_generated.emit(insight)

            except json.JSONDecodeError as e:
                error_msg = f"Agent {self.agent.name} responded with malformed JSON. Error: {e}\nRaw Response:\n{raw_response}"
                self.error_occurred.emit(self.agent.name, error_msg)
            except Exception as e:
                error_msg = f"Error processing agent {self.agent.name} response. Error: {e}\nRaw Response:\n{raw_response}"
                self.error_occurred.emit(self.agent.name, error_msg)

        except Exception as e:
            error_msg = f"Error during agent {self.agent.name} task execution: {e}"
            self.error_occurred.emit(self.agent.name, error_msg)


class ConferenceManager(QObject):
    """
    Manages multi-agent phased discussions for forensic investigations.
    Orchestrates agents, tracks phases, stores insights, and manages audit logging.
    """
    # Signals for UI updates
    phase_changed = pyqtSignal(AnalysisPhase)
    insight_added = pyqtSignal(InsightModule)
    agent_status_changed = pyqtSignal(str, str) # agent_name, status (e.g., "thinking", "idle")
    discussion_finished = pyqtSignal(str) # final_summary
    discussion_paused = pyqtSignal()
    conflict_detected = pyqtSignal(str) # conflict_summary
    audit_log_message = pyqtSignal(str) # For displaying audit logs in a UI if needed

    def __init__(self, agents: Dict[str, Agent], parent=None):
        super().__init__(parent)
        self.agents = agents # All available agents (BaseAgent instances)
        self.active_agents: Dict[str, Agent] = {}
        self.lead_ai_agent: Optional[Agent] = None
        self.discussion_topic: str = ""
        self.current_phase: AnalysisPhase = AnalysisPhase.FINISHED # Start as finished to allow advance_phase to move to INTAKE
        self.all_insights: List[InsightModule] = []
        self.is_paused: bool = False
        self.phase_controller = PhaseController() # Instantiate PhaseController

        self._worker_threads: List[QThread] = [] # To keep track of active worker threads

        # Setup audit logging directory
        conference_logs_dir = os.path.join(get_project_root(), "conversations", "conference_logs")
        os.makedirs(conference_logs_dir, exist_ok=True)
        self.audit_log_path: str = ""

    def start_discussion(self, topic: str, participant_names: List[str]):
        """
        Initializes and starts a new multi-agent phased discussion.
        """
        if self.current_phase != AnalysisPhase.FINISHED:
            logging.warning("A discussion is already in progress. Please finish or pause it first.")
            return

        self._reset_room() # Reset the room state
        self.discussion_topic = topic
        self._setup_audit_logging() # Setup audit logging *after* reset
        self._audit_log_event("discussion_started", {"topic": topic, "participants": participant_names})

        # Initialize active agents and identify Lead AI
        for name in participant_names:
            agent_instance = self.agents.get(name)
            if agent_instance:
                self.active_agents[name] = agent_instance
                # Use agent's name from BaseAgent for consistency
                if agent_instance.name == "Commander": # Commander is always the Lead AI by default
                    self.lead_ai_agent = agent_instance
                agent_instance.memory.clear_runtime_memory() # Clear memory for active agents

        if not self.lead_ai_agent:
            logging.error("Commander agent not found among participants. Lead AI required for conference.")
            self._audit_log_event("error", {"message": "Commander agent not found for conference initiation."})
            self.discussion_finished("Error: Commander required to lead conference.")
            return
        
        logging.info(f"Conference '{topic}' started with participants: {list(self.active_agents.keys())}")
        self.advance_phase() # Start the first phase

    def _reset_room(self):
        """Resets the state of the conference manager."""
        for thread in self._worker_threads: # Ensure all old threads are cleaned up
            if thread.isRunning():
                thread.quit()
                thread.wait()
        self._worker_threads.clear()

        self.discussion_topic = ""
        self.current_phase = AnalysisPhase.FINISHED
        self.all_insights.clear()
        self.active_agents.clear()
        self.lead_ai_agent = None
        self.is_paused = False
        self.audit_log_path = "" # Clear audit path as well for a fresh start
        logging.info("Conference manager reset.")


    def _setup_audit_logging(self):
        """Sets up the audit log file for the current discussion."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_filename = f"conference_{timestamp}.jsonl"
        conference_logs_dir = os.path.join(get_project_root(), "conversations", "conference_logs")
        self.audit_log_path = os.path.join(conference_logs_dir, log_filename)
        os.makedirs(os.path.dirname(self.audit_log_path), exist_ok=True)
        logging.info(f"Conference audit log created at: {self.audit_log_path}")
        self._audit_log_event("audit_log_created", {"path": self.audit_log_path})


    def _audit_log_event(self, event_type: str, details: Dict[str, Any]):
        """Appends a structured event to the audit log."""
        if not self.audit_log_path:
            # If audit_log_path is not set, log to console but don't fail
            logging.warning(f"Audit log path not set for event '{event_type}'. Logging to console only. Details: {details}")
            self.audit_log_message.emit(f"WARNING: Audit log path not set for event '{event_type}'. Details: {json.dumps(details)}")
            return

        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "phase": self.current_phase.value if self.current_phase else "N/A",
            "details": details
        }
        try:
            with open(self.audit_log_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
            self.audit_log_message.emit(json.dumps(log_entry)) # Emit for UI display
        except Exception as e:
            logging.error(f"Failed to write to audit log {self.audit_log_path} for event '{event_type}': {e}. Details: {details}")
            self.audit_log_message.emit(f"ERROR: Failed to write to audit log. Event: '{event_type}'. Error: {e}")


    def advance_phase(self):
        """
        Advances the discussion to the next logical phase.
        The Lead AI proposes the plan for the new phase.
        """
        if self.is_paused:
            logging.info("Discussion is paused. Resume to advance phase.")
            return

        next_phase = self._get_next_phase(self.current_phase)
        if next_phase == AnalysisPhase.FINISHED:
            self.finish_discussion("All phases complete.")
            return

        self.current_phase = next_phase
        self.phase_changed.emit(self.current_phase)
        self._audit_log_event("phase_advanced", {"new_phase": self.current_phase.value})
        logging.info(f"Conference advanced to phase: {self.current_phase.value}")

        # Lead AI proposes initial plan for the new phase
        if self.lead_ai_agent:
            phase_prompt = self.phase_controller.get_lead_ai_task_prompt(
                self.current_phase,
                self.discussion_topic,
                self._get_shared_blackboard_context()
            )
            self._audit_log_event("lead_ai_tasked", {"phase": self.current_phase.value, "task": "propose_phase_plan"})
            self._run_agent_task(self.lead_ai_agent, phase_prompt)
        else:
            logging.error("Lead AI agent is not set.")
            self._audit_log_event("error", {"message": "Lead AI not set, cannot advance phase."})


    def pause_discussion(self):
        """Pauses the current discussion."""
        if not self.is_paused and self.current_phase != AnalysisPhase.FINISHED:
            self.is_paused = True
            self.discussion_paused.emit()
            self._audit_log_event("discussion_paused", {})
            logging.info("Conference discussion paused.")

    def resume_discussion(self):
        """Resumes a paused discussion."""
        if self.is_paused:
            self.is_paused = False
            self.advance_phase() # Try to advance phase after resuming
            self._audit_log_event("discussion_resumed", {})
            logging.info("Conference discussion resumed.")

    def finish_discussion(self, final_summary: str):
        """Concludes the discussion."""
        self.current_phase = AnalysisPhase.FINISHED
        self._audit_log_event("discussion_finished", {"summary": final_summary})
        for thread in self._worker_threads: # Clean up any lingering worker threads
            if thread.isRunning():
                thread.quit()
                thread.wait()
        self._worker_threads.clear()
        self.discussion_finished.emit(final_summary)
        logging.info("Conference discussion formally finished.")


    def query_agent(self, agent_name: str, prompt: str):
        """
        Allows external entities (e.g., UI) to query a specific agent within the conference.
        """
        agent_instance = self.active_agents.get(agent_name)
        if not agent_instance:
            self._audit_log_event("error", {"message": f"Query attempted for non-existent or inactive agent: {agent_name}"})
            logging.warning(f"Agent '{agent_name}' is not an active participant in the conference.")
            return

        self._audit_log_event("agent_queried", {"agent": agent_name, "query_prompt": prompt})
        self._run_agent_task(agent_instance, prompt)


    def _run_agent_task(self, agent_instance: Agent, task_prompt: str, current_phase: AnalysisPhase = None):
        """
        Dispatches a task to a specific agent using a worker thread.
        """
        if current_phase is None:
            current_phase = self.current_phase # Default to current conference phase

        worker = ConferenceManagerWorker(agent_instance, task_prompt, current_phase)
        thread = QThread()
        self._worker_threads.append(thread) # Keep a reference to manage its lifecycle

        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        
        worker.insight_generated.connect(self._add_insight)
        worker.error_occurred.connect(self._handle_worker_error)
        worker.agent_thinking.connect(lambda name: self.agent_status_changed.emit(name, "thinking"))

        worker.finished.connect(lambda: self.agent_status_changed.emit(agent_instance.name, "idle")) # Use agent.name
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(lambda: self._worker_threads.remove(thread)) # Remove reference when finished
        thread.finished.connect(thread.deleteLater)
        
        thread.start()


    def _add_insight(self, insight: InsightModule):
        """Adds a new InsightModule to the collection and audits it."""
        self.all_insights.append(insight)
        self._audit_log_event("insight_generated", insight.to_dict())
        self.insight_added.emit(insight)
        logging.info(f"Insight added from {insight.agent_name} in phase {insight.phase}.")

        # --- Commander Orchestration Logic (Parse Commander's Insights) ---
        if insight.agent_name == "Commander":
            self._process_commander_insight(insight)


    def _process_commander_insight(self, insight: InsightModule):
        """
        Parses the Commander's insight to identify tasks for specialist agents
        or to manage phase progression.
        """
        if not insight.parsed_content:
            logging.warning("Commander provided an empty or unparseable insight.")
            return

        # Example: Commander assigns tasks in INTAKE or CORE_ANALYSIS phases
        if insight.phase == AnalysisPhase.INTAKE.value or insight.phase == AnalysisPhase.CORE_ANALYSIS.value:
            # Look for structured task assignments in Commander's output
            # Assuming Commander's JSON output now includes a "tasks_for_specialists" key
            tasks_for_specialists = insight.parsed_content.get("tasks_for_specialists", [])
            
            for task_item in tasks_for_specialists:
                target_agent_name = task_item.get("agent_name")
                directive = task_item.get("directive")
                
                if target_agent_name and directive:
                    if target_agent_name in self.active_agents and target_agent_name != "Commander":
                        specialist_agent = self.active_agents[target_agent_name]
                        task_prompt = self.phase_controller.get_specialist_agent_task_prompt(
                            specialist_agent.name,
                            self.current_phase,
                            self.discussion_topic,
                            self._get_shared_blackboard_context(),
                            specific_task_directive=directive
                        )
                        self._audit_log_event("task_assigned", {"agent": target_agent_name, "directive": directive})
                        self._run_agent_task(specialist_agent, task_prompt)
        
        # Other Commander decisions: advance phase, resolve conflicts, summarize, etc.
        # This part will be iteratively built as phases and features mature.
        # For now, after Lead AI's initial insight in INTAKE, allow user to advance.


    def _handle_worker_error(self, agent_name: str, error_message: str):
        """Handles errors reported by ConferenceManagerWorker."""
        self._audit_log_event("worker_error", {"agent": agent_name, "error": error_message})
        logging.error(f"Conference Manager Worker Error ({agent_name}): {error_message}")
        # Optionally, emit a signal to display error in UI
        self.insight_added.emit(InsightModule(
            agent_name=agent_name,
            phase=self.current_phase.value,
            raw_llm_output=error_message,
            parsed_content={"error": error_message, "message": "Failed to generate insight."}, # Corrected: Use curly braces for dict
            confidence=ConfidenceLevel.LOW.value,
            tags=[InsightTag.TECHNICAL.value]
        ))


    def _get_next_phase(self, current: AnalysisPhase) -> AnalysisPhase:
        """Determines the next phase in the investigation workflow."""
        phases = list(AnalysisPhase)
        try:
            # If current phase is FINISHED, it's a fresh start, so go to INTAKE
            if current == AnalysisPhase.FINISHED:
                return AnalysisPhase.INTAKE

            current_index = phases.index(current)
            if current_index < len(phases) - 1:
                return phases[current_index + 1]
            return AnalysisPhase.FINISHED
        except ValueError:
            return AnalysisPhase.INTAKE # Start from intake if current is unknown or FINISHED


    def _get_shared_blackboard_context(self) -> str:
        """
        Generates a summary of all existing insights to provide context to agents.
        This is a textual summary for the LLM.
        """
        if not self.all_insights:
            return "No previous insights in this discussion."

        context = ["--- Previous Insights ---"]
        for insight in self.all_insights:
            # Only include parsed content in the summary, not raw LLM output, for brevity
            context.append(f"[{insight.timestamp}] {insight.agent_name} ({insight.phase}) [Conf: {insight.confidence}, Tags: {', '.join(insight.tags)}]:")
            context.append(f"  Content: {json.dumps(insight.parsed_content, indent=2)}")
            context.append("")
        context.append("--- End Previous Insights ---")
        return "\n".join(context)


    # The _get_phase_specific_prompt and _detect_conflicts methods are now removed
    # as their functionality is delegated to PhaseController and Commander's prompt.

