"""
FHIR-style Pydantic models for Clinical Workflow Agent.
These models enforce strict validation and provide structured data for healthcare operations.
"""

from datetime import datetime, date
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator
import re


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    UNKNOWN = "unknown"


class AppointmentStatus(str, Enum):
    PROPOSED = "proposed"
    PENDING = "pending"
    BOOKED = "booked"
    ARRIVED = "arrived"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"
    NOSHOW = "noshow"


class InsuranceStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    UNKNOWN = "unknown"


class Specialty(str, Enum):
    CARDIOLOGY = "cardiology"
    DERMATOLOGY = "dermatology"
    NEUROLOGY = "neurology"
    ORTHOPEDICS = "orthopedics"
    PEDIATRICS = "pediatrics"
    GENERAL = "general"
    ONCOLOGY = "oncology"
    PSYCHIATRY = "psychiatry"


class Patient(BaseModel):
    """FHIR-style Patient resource."""
    id: str = Field(..., description="Unique patient identifier")
    name: str = Field(..., min_length=1, description="Patient full name")
    date_of_birth: date = Field(..., description="Patient date of birth")
    gender: Gender = Field(default=Gender.UNKNOWN, description="Patient gender")
    phone: Optional[str] = Field(None, description="Contact phone number")
    email: Optional[str] = Field(None, description="Contact email")
    address: Optional[str] = Field(None, description="Patient address")
    insurance_id: Optional[str] = Field(None, description="Insurance policy ID")
    
    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v):
        if v and not re.match(r'^\+?[\d\s-]{10,}$', v):
            raise ValueError('Invalid phone number format')
        return v
    
    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        if v and not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', v):
            raise ValueError('Invalid email format')
        return v


class InsuranceInfo(BaseModel):
    """Insurance eligibility information."""
    patient_id: str = Field(..., description="Patient ID")
    policy_id: str = Field(..., description="Insurance policy ID")
    provider_name: str = Field(..., description="Insurance provider name")
    status: InsuranceStatus = Field(..., description="Insurance status")
    coverage_start: date = Field(..., description="Coverage start date")
    coverage_end: Optional[date] = Field(None, description="Coverage end date")
    copay_amount: Optional[float] = Field(None, ge=0, description="Copay amount")
    deductible_remaining: Optional[float] = Field(None, ge=0, description="Remaining deductible")
    is_eligible: bool = Field(..., description="Whether patient is currently eligible")
    eligibility_message: str = Field(..., description="Eligibility status message")


class TimeSlot(BaseModel):
    """Available appointment time slot."""
    slot_id: str = Field(..., description="Unique slot identifier")
    start_time: datetime = Field(..., description="Slot start time")
    end_time: datetime = Field(..., description="Slot end time")
    provider_name: str = Field(..., description="Healthcare provider name")
    specialty: Specialty = Field(..., description="Medical specialty")
    location: str = Field(..., description="Appointment location")
    is_available: bool = Field(default=True, description="Slot availability")


class Appointment(BaseModel):
    """FHIR-style Appointment resource."""
    id: str = Field(..., description="Unique appointment identifier")
    patient_id: str = Field(..., description="Patient ID")
    patient_name: str = Field(..., description="Patient name")
    slot_id: str = Field(..., description="Time slot ID")
    start_time: datetime = Field(..., description="Appointment start time")
    end_time: datetime = Field(..., description="Appointment end time")
    provider_name: str = Field(..., description="Healthcare provider name")
    specialty: Specialty = Field(..., description="Medical specialty")
    location: str = Field(..., description="Appointment location")
    status: AppointmentStatus = Field(default=AppointmentStatus.BOOKED, description="Appointment status")
    reason: Optional[str] = Field(None, description="Reason for appointment")
    notes: Optional[str] = Field(None, description="Additional notes")
    created_at: datetime = Field(default_factory=datetime.now, description="Creation timestamp")
    insurance_verified: bool = Field(default=False, description="Insurance verification status")


# Request schemas for function calls

class PatientSearchQuery(BaseModel):
    """Schema for patient search requests."""
    name: Optional[str] = Field(None, description="Patient name to search for")
    patient_id: Optional[str] = Field(None, description="Patient ID to search for")
    date_of_birth: Optional[date] = Field(None, description="Patient date of birth")
    
    @field_validator('name')
    @classmethod
    def validate_name_or_id(cls, v, info):
        return v


class InsuranceCheckRequest(BaseModel):
    """Schema for insurance eligibility check requests."""
    patient_id: str = Field(..., description="Patient ID to check eligibility for")
    service_date: Optional[date] = Field(None, description="Date of service for eligibility check")


class SlotSearchRequest(BaseModel):
    """Schema for available slot search requests."""
    specialty: Specialty = Field(..., description="Medical specialty required")
    start_date: date = Field(..., description="Start date for slot search")
    end_date: Optional[date] = Field(None, description="End date for slot search")
    provider_name: Optional[str] = Field(None, description="Preferred provider name")


class BookingRequest(BaseModel):
    """Schema for appointment booking requests."""
    patient_id: str = Field(..., description="Patient ID for booking")
    slot_id: str = Field(..., description="Time slot ID to book")
    reason: Optional[str] = Field(None, description="Reason for appointment")
    notes: Optional[str] = Field(None, description="Additional notes")
    verify_insurance: bool = Field(default=True, description="Whether to verify insurance before booking")


class AppointmentRequest(BaseModel):
    """Combined request for full appointment workflow."""
    patient_name: str = Field(..., description="Patient name")
    specialty: Specialty = Field(..., description="Required medical specialty")
    preferred_date_start: date = Field(..., description="Preferred start date")
    preferred_date_end: Optional[date] = Field(None, description="Preferred end date")
    reason: Optional[str] = Field(None, description="Reason for appointment")
    check_insurance: bool = Field(default=True, description="Whether to check insurance eligibility")


class AgentResponse(BaseModel):
    """Structured response from the agent."""
    success: bool = Field(..., description="Whether the operation was successful")
    action_taken: str = Field(..., description="Description of action taken")
    data: Optional[dict] = Field(None, description="Structured response data")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    requires_human_review: bool = Field(default=False, description="Whether human review is needed")
    audit_trail: List[str] = Field(default_factory=list, description="List of actions taken for audit")
    dry_run: bool = Field(default=False, description="Whether this was a dry run")
