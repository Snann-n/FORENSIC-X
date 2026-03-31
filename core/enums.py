from enum import Enum

class AnalysisPhase(Enum):
    """Defines the distinct phases of a forensic investigation within the Conference Room."""
    INTAKE = "Intake & Prioritization"
    DATA_PREP = "Data Preparation & Validation"
    CORE_ANALYSIS = "Core Analysis"
    CORRELATION = "Correlation & Timeline"
    SYNTHESIS = "Synthesis & Refinement" # Added SYNTHESIS phase
    VERDICT = "Hypothesis & Verdict"
    REPORTING = "Reporting"
    FINISHED = "Finished"

class InsightTag(Enum):
    """Defines standard tags for classifying agent insights."""
    EVIDENCE = "EVIDENCE"
    HYPOTHESIS = "HYPOTHESIS"
    RISK = "RISK"
    RECOMMENDATION = "RECOMMENDATION"
    QUESTION = "QUESTION"
    COMMAND = "COMMAND"
    TECHNICAL = "TECHNICAL"
    BEHAVIOR = "BEHAVIOR"
    SUMMARY = "SUMMARY"
    CONFLICT = "CONFLICT"

class ConfidenceLevel(Enum):
    """Defines standard confidence levels for agent insights."""
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
    UNKNOWN = "Unknown"
