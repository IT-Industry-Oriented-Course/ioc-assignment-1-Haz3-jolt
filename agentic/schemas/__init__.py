# FHIR-style schemas for Clinical Workflow Agent
try:
    from .models import (
        Patient,
        Appointment,
        InsuranceInfo,
        TimeSlot,
        AppointmentRequest,
        PatientSearchQuery,
        InsuranceCheckRequest,
        SlotSearchRequest,
        BookingRequest,
        AgentResponse,
    )
except ImportError:
    from models import (
        Patient,
        Appointment,
        InsuranceInfo,
        TimeSlot,
        AppointmentRequest,
        PatientSearchQuery,
        InsuranceCheckRequest,
        SlotSearchRequest,
        BookingRequest,
        AgentResponse,
    )

__all__ = [
    "Patient",
    "Appointment",
    "InsuranceInfo",
    "TimeSlot",
    "AppointmentRequest",
    "PatientSearchQuery",
    "InsuranceCheckRequest",
    "SlotSearchRequest",
    "BookingRequest",
    "AgentResponse",
]
