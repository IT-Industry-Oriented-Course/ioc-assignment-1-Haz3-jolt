# Healthcare API Tools
try:
    from .healthcare_api import (
        search_patient,
        check_insurance_eligibility,
        find_available_slots,
        book_appointment,
        get_tool_definitions,
        TOOLS,
    )
except ImportError:
    from healthcare_api import (
        search_patient,
        check_insurance_eligibility,
        find_available_slots,
        book_appointment,
        get_tool_definitions,
        TOOLS,
    )

__all__ = [
    "search_patient",
    "check_insurance_eligibility", 
    "find_available_slots",
    "book_appointment",
    "get_tool_definitions",
    "TOOLS",
]
