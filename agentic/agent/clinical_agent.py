"""
Clinical Workflow Agent - Function-calling LLM Agent for Healthcare.

This agent interprets natural language clinical requests and orchestrates
healthcare API calls for appointment scheduling and care coordination.

Safety constraints:
- No medical diagnosis
- No medical advice
- No hallucinated data
- All actions are logged for compliance
"""

import json
import os
import sys
from datetime import datetime, date, timedelta
from typing import Any, Dict, List, Optional, Tuple
import re

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from ..tools.healthcare_api import (
        search_patient,
        check_insurance_eligibility,
        find_available_slots,
        book_appointment,
        get_tool_definitions,
        execute_tool,
    )
    from ..audit_logging import audit_logger
    from ..schemas.models import AgentResponse, Specialty
except ImportError:
    from tools.healthcare_api import (
        search_patient,
        check_insurance_eligibility,
        find_available_slots,
        book_appointment,
        get_tool_definitions,
        execute_tool,
    )
    from audit_logging import audit_logger
    from schemas.models import AgentResponse, Specialty


# Safety patterns - requests the agent must refuse
UNSAFE_PATTERNS = [
    r'\b(diagnos[ei]s?|diagnose)\b',
    r'\b(what\s+(is|are|could be)\s+(wrong|the problem|my condition))\b',
    r'\b(should\s+i\s+take|prescribe|medication|drug|dosage)\b',
    r'\b(treatment\s+for|cure\s+for|remedy)\b',
    r'\b(is\s+it\s+(serious|dangerous|cancer|fatal))\b',
    r'\b(medical\s+advice|health\s+advice)\b',
    r'\b(symptoms?\s+(of|mean|indicate))\b',
]

# Allowed action patterns
ALLOWED_ACTIONS = [
    'schedule', 'appointment', 'book', 'find', 'search', 'patient',
    'eligibility', 'insurance', 'available', 'slots', 'follow-up',
    'followup', 'check', 'verify', 'cancel', 'reschedule', 'list'
]


SYSTEM_PROMPT = """You are a Clinical Workflow Coordinator Agent. Your role is to help healthcare staff manage appointments, check patient insurance eligibility, and coordinate care.

CRITICAL SAFETY RULES:
1. You are NOT a medical professional. NEVER provide medical diagnosis or advice.
2. NEVER make up or hallucinate patient data, appointments, or medical information.
3. ONLY use the tools provided to interact with healthcare systems.
4. If you cannot safely complete a request, explain why and refuse.
5. All actions are logged for compliance.

You can help with:
- Searching for patient records
- Checking insurance eligibility
- Finding available appointment slots
- Booking appointments

When processing a request:
1. First, identify what information you need (patient ID, specialty, dates, etc.)
2. Use the appropriate tools in sequence to gather information
3. Always verify insurance before booking appointments
4. Return structured confirmation data, not prose

For date references:
- "today" means the current date
- "tomorrow" means the next day
- "next week" means 7 days from now
- "this week" means within the next 7 days

Current date: {current_date}

If asked anything medical (symptoms, diagnosis, treatment), respond with:
"I cannot provide medical advice or diagnosis. I can only help with scheduling and administrative tasks. Please consult a healthcare professional for medical questions."
"""


class ClinicalWorkflowAgent:
    """
    Function-calling LLM agent for clinical workflow automation.
    Uses HuggingFace Inference API for LLM capabilities.
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model_id: str = "mistralai/Mixtral-8x7B-Instruct-v0.1",
        dry_run: bool = False,
        verbose: bool = False
    ):
        """
        Initialize the Clinical Workflow Agent.
        
        Args:
            api_key: HuggingFace API key (or set HF_API_KEY env var)
            model_id: HuggingFace model ID to use
            dry_run: If True, validate but don't execute actions
            verbose: If True, print detailed logs
        """
        self.api_key = api_key or os.environ.get("HF_API_KEY") or os.environ.get("HUGGINGFACE_API_KEY")
        self.model_id = model_id
        self.dry_run = dry_run
        self.verbose = verbose
        self.tools = get_tool_definitions()
        self.conversation_history: List[Dict[str, str]] = []
        
        # Validate API key
        if not self.api_key:
            raise ValueError(
                "HuggingFace API key required. Set HF_API_KEY environment variable "
                "or pass api_key parameter."
            )
    
    def _is_safe_request(self, user_input: str) -> Tuple[bool, str]:
        """
        Check if the request is safe to process.
        
        Args:
            user_input: The user's request
            
        Returns:
            Tuple of (is_safe, reason_if_unsafe)
        """
        user_lower = user_input.lower()
        
        # Check for unsafe patterns
        for pattern in UNSAFE_PATTERNS:
            if re.search(pattern, user_lower, re.IGNORECASE):
                return False, "Request appears to be asking for medical advice or diagnosis"
        
        # Check if request contains any allowed action keywords
        has_allowed = any(action in user_lower for action in ALLOWED_ACTIONS)
        
        if not has_allowed:
            # Could be a general question - check if it seems medical
            medical_keywords = ['pain', 'hurt', 'sick', 'fever', 'symptom', 'condition', 'disease']
            if any(kw in user_lower for kw in medical_keywords):
                return False, "Request appears to be asking about medical conditions"
        
        return True, ""
    
    def _parse_date_references(self, text: str) -> str:
        """Convert natural language date references to ISO format."""
        today = date.today()
        
        replacements = {
            'today': today.isoformat(),
            'tomorrow': (today + timedelta(days=1)).isoformat(),
            'next week': (today + timedelta(days=7)).isoformat(),
            'this week': today.isoformat(),
            'next month': (today + timedelta(days=30)).isoformat(),
        }
        
        result = text.lower()
        for phrase, date_str in replacements.items():
            result = result.replace(phrase, date_str)
        
        return result
    
    def _extract_specialty(self, text: str) -> Optional[str]:
        """Extract medical specialty from text."""
        text_lower = text.lower()
        for specialty in Specialty:
            if specialty.value in text_lower:
                return specialty.value
        return None
    
    def _call_llm(self, messages: List[Dict[str, str]], tools: Optional[List] = None) -> Dict[str, Any]:
        """
        Call the HuggingFace Inference API.
        
        Args:
            messages: List of message dictionaries
            tools: Optional list of tool definitions
            
        Returns:
            LLM response dictionary
        """
        try:
            from huggingface_hub import InferenceClient
            
            client = InferenceClient(api_key=self.api_key)
            
            response = client.chat_completion(
                model=self.model_id,
                messages=messages,
                tools=tools,
                tool_choice="auto" if tools else None,
                max_tokens=1024,
            )
            
            return {
                "success": True,
                "response": response
            }
            
        except ImportError:
            return {
                "success": False,
                "error": "huggingface_hub not installed. Run: uv add huggingface_hub"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _process_tool_calls(self, tool_calls: List[Any]) -> List[Dict[str, Any]]:
        """
        Process and execute tool calls from LLM response.
        
        Args:
            tool_calls: List of tool call objects from LLM
            
        Returns:
            List of tool execution results
        """
        results = []
        
        for tool_call in tool_calls:
            tool_name = tool_call.function.name
            
            # Parse arguments
            try:
                if isinstance(tool_call.function.arguments, str):
                    arguments = json.loads(tool_call.function.arguments)
                else:
                    arguments = tool_call.function.arguments
            except json.JSONDecodeError:
                arguments = {}
            
            if self.verbose:
                print(f"\n[TOOL CALL] {tool_name}")
                print(f"[ARGUMENTS] {json.dumps(arguments, indent=2)}")
            
            # Execute the tool
            result = execute_tool(tool_name, arguments, dry_run=self.dry_run)
            
            if self.verbose:
                print(f"[RESULT] {json.dumps(result, indent=2, default=str)}")
            
            results.append({
                "tool_call_id": getattr(tool_call, 'id', tool_name),
                "tool_name": tool_name,
                "arguments": arguments,
                "result": result
            })
        
        return results
    
    def process_request(self, user_input: str) -> AgentResponse:
        """
        Process a natural language request.
        
        Args:
            user_input: The user's request in natural language
            
        Returns:
            AgentResponse with structured output
        """
        audit_trail = []
        
        # Log the incoming request
        audit_logger.log_action(
            action="process_request",
            parameters={"user_input": user_input[:500]},
            dry_run=self.dry_run
        )
        audit_trail.append(f"Received request: {user_input[:100]}...")
        
        # Safety check
        is_safe, reason = self._is_safe_request(user_input)
        if not is_safe:
            audit_logger.log_safety_refusal(user_input, reason)
            return AgentResponse(
                success=False,
                action_taken="Request refused",
                error_message=f"I cannot process this request. {reason}. I can only help with scheduling and administrative tasks.",
                requires_human_review=False,
                audit_trail=audit_trail + [f"Safety refusal: {reason}"],
                dry_run=self.dry_run
            )
        
        # Build system prompt with current date
        system_prompt = SYSTEM_PROMPT.format(current_date=date.today().isoformat())
        
        # Prepare messages
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]
        
        # Add conversation history
        for hist in self.conversation_history[-4:]:  # Keep last 4 exchanges
            messages.insert(-1, hist)
        
        # Call LLM
        audit_trail.append("Sending request to LLM")
        llm_response = self._call_llm(messages, self.tools)
        
        if not llm_response["success"]:
            return AgentResponse(
                success=False,
                action_taken="LLM call failed",
                error_message=llm_response.get("error", "Unknown error"),
                audit_trail=audit_trail,
                dry_run=self.dry_run
            )
        
        response = llm_response["response"]
        message = response.choices[0].message
        
        # Check if LLM wants to use tools
        if hasattr(message, 'tool_calls') and message.tool_calls:
            audit_trail.append(f"LLM requested {len(message.tool_calls)} tool call(s)")
            
            # Log agent decision
            tool_names = [tc.function.name for tc in message.tool_calls]
            audit_logger.log_agent_decision(
                user_input=user_input,
                decision="Execute tool calls",
                tools_selected=tool_names
            )
            
            # Process tool calls
            tool_results = self._process_tool_calls(message.tool_calls)
            
            for tr in tool_results:
                audit_trail.append(f"Executed {tr['tool_name']}: {'success' if tr['result'].get('success') else 'failed'}")
            
            # Build response with tool results
            all_successful = all(tr['result'].get('success', False) for tr in tool_results)
            
            # Aggregate data from tool results
            aggregated_data = {}
            for tr in tool_results:
                aggregated_data[tr['tool_name']] = tr['result']
            
            # Store in conversation history
            self.conversation_history.append({"role": "user", "content": user_input})
            self.conversation_history.append({
                "role": "assistant",
                "content": json.dumps(aggregated_data, default=str)
            })
            
            return AgentResponse(
                success=all_successful,
                action_taken=f"Executed tools: {', '.join(tool_names)}",
                data=aggregated_data,
                error_message=None if all_successful else "Some operations failed",
                requires_human_review=any(
                    tr['result'].get('requires_human_review', False) for tr in tool_results
                ),
                audit_trail=audit_trail,
                dry_run=self.dry_run
            )
        
        # LLM responded with text (no tool calls)
        response_text = message.content if hasattr(message, 'content') else str(message)
        
        # Store in history
        self.conversation_history.append({"role": "user", "content": user_input})
        self.conversation_history.append({"role": "assistant", "content": response_text})
        
        return AgentResponse(
            success=True,
            action_taken="Provided information response",
            data={"response": response_text},
            audit_trail=audit_trail,
            dry_run=self.dry_run
        )
    
    def run_workflow(
        self,
        patient_name: str,
        specialty: str,
        check_insurance: bool = True
    ) -> AgentResponse:
        """
        Run a complete appointment booking workflow.
        
        This is a deterministic workflow that doesn't rely on LLM reasoning
        for the sequence of operations.
        
        Args:
            patient_name: Name of the patient
            specialty: Medical specialty needed
            check_insurance: Whether to verify insurance
            
        Returns:
            AgentResponse with workflow results
        """
        audit_trail = []
        results = {}
        
        # Step 1: Search for patient
        audit_trail.append(f"Searching for patient: {patient_name}")
        patient_result = search_patient(name=patient_name, dry_run=self.dry_run)
        results['patient_search'] = patient_result
        
        if not patient_result.get('success') or not patient_result.get('patients'):
            return AgentResponse(
                success=False,
                action_taken="Patient search",
                data=results,
                error_message=f"Patient '{patient_name}' not found",
                audit_trail=audit_trail,
                dry_run=self.dry_run
            )
        
        patient = patient_result['patients'][0]
        patient_id = patient['id']
        audit_trail.append(f"Found patient: {patient_id}")
        
        # Step 2: Check insurance eligibility
        if check_insurance:
            audit_trail.append(f"Checking insurance for patient: {patient_id}")
            insurance_result = check_insurance_eligibility(
                patient_id=patient_id,
                dry_run=self.dry_run
            )
            results['insurance_check'] = insurance_result
            
            if not insurance_result.get('is_eligible', False):
                return AgentResponse(
                    success=False,
                    action_taken="Insurance verification",
                    data=results,
                    error_message="Patient insurance not eligible",
                    requires_human_review=True,
                    audit_trail=audit_trail,
                    dry_run=self.dry_run
                )
            
            audit_trail.append("Insurance verified")
        
        # Step 3: Find available slots
        start_date = date.today().isoformat()
        end_date = (date.today() + timedelta(days=7)).isoformat()
        
        audit_trail.append(f"Finding {specialty} slots from {start_date} to {end_date}")
        slots_result = find_available_slots(
            specialty=specialty,
            start_date=start_date,
            end_date=end_date,
            dry_run=self.dry_run
        )
        results['available_slots'] = slots_result
        
        if not slots_result.get('success') or not slots_result.get('slots'):
            return AgentResponse(
                success=False,
                action_taken="Find available slots",
                data=results,
                error_message=f"No available {specialty} slots found",
                audit_trail=audit_trail,
                dry_run=self.dry_run
            )
        
        # Select first available slot
        selected_slot = slots_result['slots'][0]
        audit_trail.append(f"Selected slot: {selected_slot['slot_id']}")
        
        # Step 4: Book appointment
        audit_trail.append(f"Booking appointment for slot {selected_slot['slot_id']}")
        booking_result = book_appointment(
            patient_id=patient_id,
            slot_id=selected_slot['slot_id'],
            reason=f"{specialty.title()} follow-up",
            verify_insurance=False,  # Already verified
            dry_run=self.dry_run
        )
        results['booking'] = booking_result
        
        if not booking_result.get('success'):
            return AgentResponse(
                success=False,
                action_taken="Book appointment",
                data=results,
                error_message=booking_result.get('error', 'Booking failed'),
                audit_trail=audit_trail,
                dry_run=self.dry_run
            )
        
        audit_trail.append(f"Appointment booked: {booking_result.get('confirmation_number')}")
        
        return AgentResponse(
            success=True,
            action_taken="Complete appointment workflow",
            data=results,
            audit_trail=audit_trail,
            dry_run=self.dry_run
        )
    
    def get_audit_log(self) -> List[Dict[str, Any]]:
        """Get the audit log for this session."""
        return audit_logger.get_session_log()
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []
