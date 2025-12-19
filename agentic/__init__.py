# Clinical Workflow Agent Package
from .agent import ClinicalWorkflowAgent
from .schemas import (
    Patient,
    Appointment,
    InsuranceInfo,
    TimeSlot,
    AgentResponse,
)
from .tools import (
    search_patient,
    check_insurance_eligibility,
    find_available_slots,
    book_appointment,
)
from .audit_logging import audit_logger

__version__ = "0.1.0"
__all__ = [
    "ClinicalWorkflowAgent",
    "Patient",
    "Appointment",
    "InsuranceInfo",
    "TimeSlot",
    "AgentResponse",
    "search_patient",
    "check_insurance_eligibility",
    "find_available_slots",
    "book_appointment",
    "audit_logger",
]
