# Clinical Workflow Agent

A function-calling LLM agent for healthcare appointment scheduling and care coordination.

## 🎯 Overview

This agent acts as an **intelligent coordinator** for clinical workflows, NOT as a medical advisor. It interprets natural-language requests from clinicians/admins and safely interacts with healthcare APIs.

### What it does:
- ✅ Search for patient records
- ✅ Check insurance eligibility
- ✅ Find available appointment slots
- ✅ Book appointments with validation
- ✅ Log all actions for compliance audit

### What it explicitly REFUSES to do:
- ❌ Provide medical diagnosis
- ❌ Give medical advice
- ❌ Hallucinate patient data
- ❌ Execute hidden operations

## 🏗️ Architecture

```
agentic/
├── agent/                 # LLM Agent core
│   ├── __init__.py
│   └── clinical_agent.py  # Main agent with function calling
├── schemas/               # FHIR-style Pydantic models
│   ├── __init__.py
│   └── models.py          # Patient, Appointment, Insurance schemas
├── tools/                 # Healthcare API tools
│   ├── __init__.py
│   └── healthcare_api.py  # Mock APIs with JSON schemas
├── audit_logging/         # Audit logging for compliance
│   ├── __init__.py
│   └── audit_log.py       # Thread-safe audit logger
├── main.py                # CLI entry point
└── requirements.txt       # Dependencies list
```

## 🚀 Setup

### 1. Install Dependencies

```bash
# Using uv (recommended)
uv add pydantic huggingface-hub python-dotenv

# Or add to pyproject.toml manually:
# pydantic>=2.0.0
# huggingface-hub>=0.20.0
# python-dotenv>=1.0.0
```

### 2. Set Environment Variables

```bash
# Create .env file or export directly
export HF_API_KEY="your-huggingface-api-key"
```

Get your API key from: https://huggingface.co/settings/tokens

### 3. Run the Agent

```bash
# Interactive mode (full LLM capabilities)
uv run python -m agentic.main interactive

# Demo mode (works without API key)
uv run python -m agentic.main demo

# Direct workflow execution
uv run python -m agentic.main workflow --patient "Ravi Kumar" --specialty cardiology

# Search for a patient
uv run python -m agentic.main search --name "Sarah"
```

## 💡 Usage Examples

### Interactive Mode Commands

```
help                    - Show available commands
search <name>           - Search for a patient by name
insurance <patient_id>  - Check insurance eligibility
slots <specialty>       - Find available appointment slots
book <patient_id> <slot_id> - Book an appointment
workflow                - Run complete booking workflow
demo                    - Run a demo with sample data
audit                   - Show audit log summary
export                  - Export audit log for compliance
dry-run on/off          - Toggle dry-run mode
quit/exit               - Exit the agent
```

### Natural Language Requests

```
"Schedule a cardiology follow-up for patient Ravi Kumar next week"
"Check insurance eligibility for patient P001"
"Find available dermatology appointments"
"Search for patient Sarah Johnson"
```

### Programmatic Usage

```python
from agentic.agent import ClinicalWorkflowAgent

# Initialize agent
agent = ClinicalWorkflowAgent(
    api_key="your-hf-api-key",
    model_id="mistralai/Mixtral-8x7B-Instruct-v0.1",
    dry_run=False,
    verbose=True
)

# Process natural language request
response = agent.process_request(
    "Schedule a cardiology follow-up for patient Ravi Kumar"
)
print(response.model_dump())

# Or run deterministic workflow
response = agent.run_workflow(
    patient_name="Ravi Kumar",
    specialty="cardiology",
    check_insurance=True
)
print(response.data)
```

## 🔧 Function Schemas

The agent exposes these functions for LLM tool calling:

### `search_patient`
```json
{
  "name": "search_patient",
  "parameters": {
    "name": "string (optional)",
    "patient_id": "string (optional)",
    "date_of_birth": "YYYY-MM-DD (optional)"
  }
}
```

### `check_insurance_eligibility`
```json
{
  "name": "check_insurance_eligibility",
  "parameters": {
    "patient_id": "string (required)",
    "service_date": "YYYY-MM-DD (optional)"
  }
}
```

### `find_available_slots`
```json
{
  "name": "find_available_slots",
  "parameters": {
    "specialty": "cardiology|dermatology|neurology|...",
    "start_date": "YYYY-MM-DD (required)",
    "end_date": "YYYY-MM-DD (optional)",
    "provider_name": "string (optional)"
  }
}
```

### `book_appointment`
```json
{
  "name": "book_appointment",
  "parameters": {
    "patient_id": "string (required)",
    "slot_id": "string (required)",
    "reason": "string (optional)",
    "notes": "string (optional)",
    "verify_insurance": "boolean (default: true)"
  }
}
```

## 🔒 Safety & Compliance

### Safety Patterns

The agent refuses requests that:
- Ask for diagnosis or medical advice
- Request medication recommendations
- Inquire about symptoms or conditions
- Ask "what's wrong" type questions

### Audit Logging

All actions are logged to `audit_logs/` with:
- Timestamp
- Action name
- Parameters (sanitized)
- Success/failure status
- Session ID
- Dry-run indicator

Export audit logs for compliance:
```bash
uv run python -m agentic.main interactive
> export
# Creates: audit_export_YYYY-MM-DD.json
```

## 🧪 Dry-Run Mode

Test workflows without making changes:

```bash
# CLI flag
uv run python -m agentic.main workflow --patient "Ravi Kumar" --specialty cardiology --dry-run

# Or toggle in interactive mode
> dry-run on
> workflow
```

## 📊 Mock Data

The POC includes mock patient data for testing:

| Patient ID | Name          | Insurance Status |
|------------|---------------|------------------|
| P001       | Ravi Kumar    | Active ✅        |
| P002       | Sarah Johnson | Active ✅        |
| P003       | Michael Chen  | Inactive ❌      |

## 🤖 Supported Models

The agent uses HuggingFace Inference API. Recommended models:

- `mistralai/Mixtral-8x7B-Instruct-v0.1` (default)
- `meta-llama/Llama-2-70b-chat-hf`
- `mistralai/Mistral-7B-Instruct-v0.2`

Change model:
```bash
uv run python -m agentic.main interactive --model "meta-llama/Llama-2-70b-chat-hf"
```

## 📝 License

MIT License
