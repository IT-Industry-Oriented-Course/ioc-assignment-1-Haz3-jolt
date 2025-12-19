"""
Mock Healthcare APIs for Clinical Workflow Agent.
These simulate real healthcare API endpoints for the POC.
In production, these would be replaced with actual API calls.
"""

from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
import uuid
import random
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from ..schemas.models import (
        Patient,
        InsuranceInfo,
        TimeSlot,
        Appointment,
        InsuranceStatus,
        AppointmentStatus,
        Specialty,
        Gender,
    )
    from ..audit_logging import audit_logger
except ImportError:
    from schemas.models import (
        Patient,
        InsuranceInfo,
        TimeSlot,
        Appointment,
        InsuranceStatus,
        AppointmentStatus,
        Specialty,
        Gender,
    )
    from audit_logging import audit_logger


# Mock database - simulates external healthcare systems
MOCK_PATIENTS: Dict[str, Patient] = {
    "P001": Patient(
        id="P001",
        name="Ravi Kumar",
        date_of_birth=date(1985, 3, 15),
        gender=Gender.MALE,
        phone="+1-555-0101",
        email="ravi.kumar@email.com",
        address="123 Health St, Medical City, MC 12345",
        insurance_id="INS-001"
    ),
    "P002": Patient(
        id="P002",
        name="Sarah Johnson",
        date_of_birth=date(1990, 7, 22),
        gender=Gender.FEMALE,
        phone="+1-555-0102",
        email="sarah.j@email.com",
        address="456 Wellness Ave, Care Town, CT 67890",
        insurance_id="INS-002"
    ),
    "P003": Patient(
        id="P003",
        name="Michael Chen",
        date_of_birth=date(1978, 11, 8),
        gender=Gender.MALE,
        phone="+1-555-0103",
        email="m.chen@email.com",
        address="789 Medical Blvd, Health City, HC 11111",
        insurance_id="INS-003"
    ),
}

MOCK_INSURANCE: Dict[str, InsuranceInfo] = {
    "INS-001": InsuranceInfo(
        patient_id="P001",
        policy_id="INS-001",
        provider_name="HealthFirst Insurance",
        status=InsuranceStatus.ACTIVE,
        coverage_start=date(2024, 1, 1),
        coverage_end=date(2025, 12, 31),
        copay_amount=25.00,
        deductible_remaining=500.00,
        is_eligible=True,
        eligibility_message="Patient is eligible for services. Copay: $25.00"
    ),
    "INS-002": InsuranceInfo(
        patient_id="P002",
        policy_id="INS-002",
        provider_name="MediCare Plus",
        status=InsuranceStatus.ACTIVE,
        coverage_start=date(2024, 6, 1),
        coverage_end=date(2025, 5, 31),
        copay_amount=30.00,
        deductible_remaining=200.00,
        is_eligible=True,
        eligibility_message="Patient is eligible. Specialist visits covered with $30 copay."
    ),
    "INS-003": InsuranceInfo(
        patient_id="P003",
        policy_id="INS-003",
        provider_name="United Health",
        status=InsuranceStatus.INACTIVE,
        coverage_start=date(2023, 1, 1),
        coverage_end=date(2024, 12, 31),
        copay_amount=0.00,
        deductible_remaining=0.00,
        is_eligible=False,
        eligibility_message="Coverage expired. Patient needs to renew insurance policy."
    ),
}

MOCK_PROVIDERS = {
    Specialty.CARDIOLOGY: ["Dr. Amanda Heart", "Dr. Robert Pulse"],
    Specialty.DERMATOLOGY: ["Dr. Skin Williams", "Dr. Clara Dermis"],
    Specialty.NEUROLOGY: ["Dr. Brian Nerve", "Dr. Nina Cortex"],
    Specialty.ORTHOPEDICS: ["Dr. Bone Johnson", "Dr. Joint Smith"],
    Specialty.PEDIATRICS: ["Dr. Child Care", "Dr. Young Wong"],
    Specialty.GENERAL: ["Dr. General Lee", "Dr. Family Practice"],
    Specialty.ONCOLOGY: ["Dr. Cancer Research", "Dr. Tumor Fighter"],
    Specialty.PSYCHIATRY: ["Dr. Mind Well", "Dr. Mental Health"],
}

MOCK_APPOINTMENTS: Dict[str, Appointment] = {}


def search_patient(
    name: Optional[str] = None,
    patient_id: Optional[str] = None,
    date_of_birth: Optional[str] = None,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Search for patients in the healthcare system.
    
    Args:
        name: Patient name to search for (partial match supported)
        patient_id: Exact patient ID to look up
        date_of_birth: Patient's date of birth (YYYY-MM-DD format)
        dry_run: If True, only validate inputs without executing
        
    Returns:
        Dictionary containing matched patients or error information
    """
    audit_logger.log_action(
        action="search_patient",
        parameters={"name": name, "patient_id": patient_id, "date_of_birth": date_of_birth},
        dry_run=dry_run
    )
    
    if dry_run:
        return {
            "success": True,
            "dry_run": True,
            "message": "Validated: Patient search would be executed with provided parameters",
            "parameters_validated": {
                "name": name,
                "patient_id": patient_id,
                "date_of_birth": date_of_birth
            }
        }
    
    results = []
    
    # Search by patient ID (exact match)
    if patient_id:
        if patient_id in MOCK_PATIENTS:
            results.append(MOCK_PATIENTS[patient_id].model_dump())
    
    # Search by name (partial match, case-insensitive)
    if name:
        name_lower = name.lower()
        for patient in MOCK_PATIENTS.values():
            if name_lower in patient.name.lower():
                patient_dict = patient.model_dump()
                if patient_dict not in results:
                    results.append(patient_dict)
    
    # Search by date of birth
    if date_of_birth:
        try:
            dob = date.fromisoformat(date_of_birth) if isinstance(date_of_birth, str) else date_of_birth
            for patient in MOCK_PATIENTS.values():
                if patient.date_of_birth == dob:
                    patient_dict = patient.model_dump()
                    if patient_dict not in results:
                        results.append(patient_dict)
        except ValueError:
            return {
                "success": False,
                "error": "Invalid date format. Use YYYY-MM-DD.",
                "patients": []
            }
    
    # Convert date objects to strings for JSON serialization
    for result in results:
        if isinstance(result.get('date_of_birth'), date):
            result['date_of_birth'] = result['date_of_birth'].isoformat()
    
    audit_logger.log_action(
        action="search_patient_result",
        parameters={"found_count": len(results)},
        dry_run=False
    )
    
    return {
        "success": True,
        "patients": results,
        "count": len(results),
        "message": f"Found {len(results)} patient(s) matching criteria"
    }


def check_insurance_eligibility(
    patient_id: str,
    service_date: Optional[str] = None,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Check insurance eligibility for a patient.
    
    Args:
        patient_id: The patient's ID
        service_date: Date of service for eligibility check (YYYY-MM-DD)
        dry_run: If True, only validate inputs without executing
        
    Returns:
        Dictionary containing insurance eligibility information
    """
    audit_logger.log_action(
        action="check_insurance_eligibility",
        parameters={"patient_id": patient_id, "service_date": service_date},
        dry_run=dry_run
    )
    
    if dry_run:
        return {
            "success": True,
            "dry_run": True,
            "message": "Validated: Insurance eligibility check would be executed",
            "parameters_validated": {
                "patient_id": patient_id,
                "service_date": service_date
            }
        }
    
    # Check if patient exists
    if patient_id not in MOCK_PATIENTS:
        return {
            "success": False,
            "error": f"Patient with ID '{patient_id}' not found",
            "is_eligible": False
        }
    
    patient = MOCK_PATIENTS[patient_id]
    
    # Check if patient has insurance
    if not patient.insurance_id or patient.insurance_id not in MOCK_INSURANCE:
        return {
            "success": True,
            "is_eligible": False,
            "patient_id": patient_id,
            "message": "No insurance information on file for this patient"
        }
    
    insurance = MOCK_INSURANCE[patient.insurance_id]
    
    # Check service date against coverage period
    check_date = date.today()
    if service_date:
        try:
            check_date = date.fromisoformat(service_date) if isinstance(service_date, str) else service_date
        except ValueError:
            return {
                "success": False,
                "error": "Invalid date format. Use YYYY-MM-DD."
            }
    
    # Verify coverage is valid for the service date
    is_covered = (
        insurance.coverage_start <= check_date and
        (insurance.coverage_end is None or insurance.coverage_end >= check_date)
    )
    
    result = insurance.model_dump()
    result['coverage_valid_for_date'] = is_covered
    result['service_date_checked'] = check_date.isoformat()
    
    # Convert date objects to strings
    for key in ['coverage_start', 'coverage_end']:
        if isinstance(result.get(key), date):
            result[key] = result[key].isoformat()
    
    return {
        "success": True,
        "insurance_info": result,
        "is_eligible": insurance.is_eligible and is_covered,
        "message": insurance.eligibility_message if insurance.is_eligible and is_covered else "Patient not eligible for service on specified date"
    }


def find_available_slots(
    specialty: str,
    start_date: str,
    end_date: Optional[str] = None,
    provider_name: Optional[str] = None,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Find available appointment slots for a given specialty and date range.
    
    Args:
        specialty: Medical specialty (cardiology, dermatology, etc.)
        start_date: Start date for search (YYYY-MM-DD)
        end_date: End date for search (YYYY-MM-DD), defaults to 7 days from start
        provider_name: Optional preferred provider name
        dry_run: If True, only validate inputs without executing
        
    Returns:
        Dictionary containing available time slots
    """
    audit_logger.log_action(
        action="find_available_slots",
        parameters={
            "specialty": specialty,
            "start_date": start_date,
            "end_date": end_date,
            "provider_name": provider_name
        },
        dry_run=dry_run
    )
    
    # Validate specialty
    try:
        specialty_enum = Specialty(specialty.lower())
    except ValueError:
        valid_specialties = [s.value for s in Specialty]
        return {
            "success": False,
            "error": f"Invalid specialty. Valid options: {valid_specialties}"
        }
    
    # Parse dates
    try:
        start = date.fromisoformat(start_date) if isinstance(start_date, str) else start_date
        if end_date:
            end = date.fromisoformat(end_date) if isinstance(end_date, str) else end_date
        else:
            end = start + timedelta(days=7)
    except ValueError:
        return {
            "success": False,
            "error": "Invalid date format. Use YYYY-MM-DD."
        }
    
    if dry_run:
        return {
            "success": True,
            "dry_run": True,
            "message": "Validated: Slot search would be executed",
            "parameters_validated": {
                "specialty": specialty,
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "provider_name": provider_name
            }
        }
    
    # Generate mock available slots
    slots = []
    providers = MOCK_PROVIDERS.get(specialty_enum, ["Dr. General Practitioner"])
    
    # Filter by provider if specified
    if provider_name:
        providers = [p for p in providers if provider_name.lower() in p.lower()]
        if not providers:
            providers = MOCK_PROVIDERS.get(specialty_enum, ["Dr. General Practitioner"])
    
    current_date = start
    slot_counter = 0
    
    while current_date <= end and slot_counter < 10:  # Limit to 10 slots
        # Skip weekends
        if current_date.weekday() < 5:  # Monday = 0, Friday = 4
            for hour in [9, 10, 11, 14, 15, 16]:  # Available hours
                if random.random() > 0.4:  # 60% chance slot is available
                    provider = random.choice(providers)
                    slot = TimeSlot(
                        slot_id=f"SLOT-{uuid.uuid4().hex[:8].upper()}",
                        start_time=datetime.combine(current_date, datetime.min.time().replace(hour=hour)),
                        end_time=datetime.combine(current_date, datetime.min.time().replace(hour=hour + 1)),
                        provider_name=provider,
                        specialty=specialty_enum,
                        location="Medical Center - Building A",
                        is_available=True
                    )
                    slot_dict = slot.model_dump()
                    # Convert datetime to string
                    slot_dict['start_time'] = slot_dict['start_time'].isoformat()
                    slot_dict['end_time'] = slot_dict['end_time'].isoformat()
                    slots.append(slot_dict)
                    slot_counter += 1
                    
                    if slot_counter >= 10:
                        break
        
        current_date += timedelta(days=1)
    
    return {
        "success": True,
        "slots": slots,
        "count": len(slots),
        "specialty": specialty,
        "date_range": {
            "start": start.isoformat(),
            "end": end.isoformat()
        },
        "message": f"Found {len(slots)} available slots for {specialty}"
    }


def book_appointment(
    patient_id: str,
    slot_id: str,
    reason: Optional[str] = None,
    notes: Optional[str] = None,
    verify_insurance: bool = True,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Book an appointment for a patient.
    
    Args:
        patient_id: The patient's ID
        slot_id: The time slot ID to book
        reason: Reason for the appointment
        notes: Additional notes
        verify_insurance: Whether to verify insurance before booking
        dry_run: If True, only validate inputs without executing
        
    Returns:
        Dictionary containing booking confirmation or error
    """
    audit_logger.log_action(
        action="book_appointment",
        parameters={
            "patient_id": patient_id,
            "slot_id": slot_id,
            "reason": reason,
            "verify_insurance": verify_insurance
        },
        dry_run=dry_run
    )
    
    # Validate patient exists
    if patient_id not in MOCK_PATIENTS:
        return {
            "success": False,
            "error": f"Patient with ID '{patient_id}' not found"
        }
    
    patient = MOCK_PATIENTS[patient_id]
    
    if dry_run:
        return {
            "success": True,
            "dry_run": True,
            "message": "Validated: Appointment would be booked with provided parameters",
            "parameters_validated": {
                "patient_id": patient_id,
                "patient_name": patient.name,
                "slot_id": slot_id,
                "reason": reason,
                "verify_insurance": verify_insurance
            }
        }
    
    # Check insurance if required
    insurance_verified = False
    if verify_insurance:
        eligibility = check_insurance_eligibility(patient_id)
        if not eligibility.get("is_eligible", False):
            return {
                "success": False,
                "error": "Insurance verification failed",
                "insurance_status": eligibility.get("message", "Unknown insurance issue"),
                "requires_human_review": True
            }
        insurance_verified = True
    
    # Create the appointment (in real scenario, would validate slot_id against actual slots)
    # For POC, we create a mock appointment
    appointment_id = f"APT-{uuid.uuid4().hex[:8].upper()}"
    
    # Simulate slot details (in production, would fetch from database)
    appointment_time = datetime.now() + timedelta(days=random.randint(1, 7))
    
    appointment = Appointment(
        id=appointment_id,
        patient_id=patient_id,
        patient_name=patient.name,
        slot_id=slot_id,
        start_time=appointment_time,
        end_time=appointment_time + timedelta(hours=1),
        provider_name="Dr. Assigned Provider",
        specialty=Specialty.CARDIOLOGY,  # Would come from slot in production
        location="Medical Center - Building A",
        status=AppointmentStatus.BOOKED,
        reason=reason,
        notes=notes,
        insurance_verified=insurance_verified
    )
    
    # Store the appointment
    MOCK_APPOINTMENTS[appointment_id] = appointment
    
    result = appointment.model_dump()
    # Convert datetime objects to strings
    for key in ['start_time', 'end_time', 'created_at']:
        if isinstance(result.get(key), datetime):
            result[key] = result[key].isoformat()
    
    audit_logger.log_action(
        action="book_appointment_success",
        parameters={"appointment_id": appointment_id, "patient_id": patient_id},
        dry_run=False
    )
    
    return {
        "success": True,
        "appointment": result,
        "message": f"Appointment {appointment_id} successfully booked for {patient.name}",
        "confirmation_number": appointment_id
    }


# Tool definitions for LLM function calling
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_patient",
            "description": "Search for patients in the healthcare system by name, patient ID, or date of birth. Use this to find patient records before scheduling appointments or checking eligibility.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Patient's name to search for (supports partial matching)"
                    },
                    "patient_id": {
                        "type": "string",
                        "description": "Exact patient ID to look up"
                    },
                    "date_of_birth": {
                        "type": "string",
                        "description": "Patient's date of birth in YYYY-MM-DD format"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_insurance_eligibility",
            "description": "Check a patient's insurance eligibility status. This verifies if the patient has active insurance coverage and what their copay and deductible amounts are.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_id": {
                        "type": "string",
                        "description": "The patient's unique ID"
                    },
                    "service_date": {
                        "type": "string",
                        "description": "Date of service to check eligibility for (YYYY-MM-DD format). Defaults to today if not specified."
                    }
                },
                "required": ["patient_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "find_available_slots",
            "description": "Find available appointment time slots for a specific medical specialty within a date range. Use this to see what appointment times are available before booking.",
            "parameters": {
                "type": "object",
                "properties": {
                    "specialty": {
                        "type": "string",
                        "enum": ["cardiology", "dermatology", "neurology", "orthopedics", "pediatrics", "general", "oncology", "psychiatry"],
                        "description": "The medical specialty for the appointment"
                    },
                    "start_date": {
                        "type": "string",
                        "description": "Start date for slot search in YYYY-MM-DD format"
                    },
                    "end_date": {
                        "type": "string",
                        "description": "End date for slot search in YYYY-MM-DD format. Defaults to 7 days from start date."
                    },
                    "provider_name": {
                        "type": "string",
                        "description": "Preferred healthcare provider's name (optional)"
                    }
                },
                "required": ["specialty", "start_date"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "book_appointment",
            "description": "Book an appointment for a patient. This creates a confirmed appointment in the system. Always verify insurance eligibility before booking unless explicitly told not to.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_id": {
                        "type": "string",
                        "description": "The patient's unique ID"
                    },
                    "slot_id": {
                        "type": "string",
                        "description": "The time slot ID to book (obtained from find_available_slots)"
                    },
                    "reason": {
                        "type": "string",
                        "description": "Reason for the appointment (e.g., 'Follow-up', 'Annual checkup')"
                    },
                    "notes": {
                        "type": "string",
                        "description": "Additional notes for the appointment"
                    },
                    "verify_insurance": {
                        "type": "boolean",
                        "description": "Whether to verify insurance before booking. Defaults to true."
                    }
                },
                "required": ["patient_id", "slot_id"]
            }
        }
    }
]


def get_tool_definitions() -> List[Dict[str, Any]]:
    """Return the tool definitions for LLM function calling."""
    return TOOLS


# Tool execution mapping
TOOL_FUNCTIONS = {
    "search_patient": search_patient,
    "check_insurance_eligibility": check_insurance_eligibility,
    "find_available_slots": find_available_slots,
    "book_appointment": book_appointment,
}


def execute_tool(tool_name: str, arguments: Dict[str, Any], dry_run: bool = False) -> Dict[str, Any]:
    """
    Execute a tool by name with given arguments.
    
    Args:
        tool_name: Name of the tool to execute
        arguments: Dictionary of arguments to pass to the tool
        dry_run: If True, only validate without executing
        
    Returns:
        Tool execution result
    """
    if tool_name not in TOOL_FUNCTIONS:
        return {
            "success": False,
            "error": f"Unknown tool: {tool_name}"
        }
    
    try:
        # Add dry_run to arguments
        arguments['dry_run'] = dry_run
        return TOOL_FUNCTIONS[tool_name](**arguments)
    except Exception as e:
        audit_logger.log_error(
            action=tool_name,
            error=str(e),
            parameters=arguments
        )
        return {
            "success": False,
            "error": f"Tool execution failed: {str(e)}"
        }
