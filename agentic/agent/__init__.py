# Clinical Workflow Agent
try:
    from .clinical_agent import ClinicalWorkflowAgent
except ImportError:
    from clinical_agent import ClinicalWorkflowAgent

__all__ = ["ClinicalWorkflowAgent"]
