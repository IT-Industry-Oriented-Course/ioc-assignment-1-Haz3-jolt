[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/HkHTIwfX)
[![Open in Visual Studio Code](https://classroom.github.com/assets/open-in-vscode-2e0aaae1b6195c2367325f4f02e2d04e9abb55f0b24a779b69b11b9e10269abc.svg)](https://classroom.github.com/online_ide?assignment_repo_id=22076692&assignment_repo_type=AssignmentRepo)

# Clinical Workflow Agent

A function-calling LLM agent for healthcare appointment scheduling and care coordination.

## 🎯 Overview

This agent acts as an **intelligent coordinator** for clinical workflows, NOT a medical advisor. It interprets natural-language requests from clinicians/admins and safely interacts with healthcare APIs.

### ✅ What it does:
- Search for patient records
- Check insurance eligibility
- Find available appointment slots
- Book appointments with validation
- Log all actions for compliance audit

### ❌ What it refuses to do:
- Provide medical diagnosis
- Give medical advice
- Hallucinate patient data
- Execute hidden operations

## 🏗️ Project Structure

```
agentic/
├── agent/                 # LLM Agent core
│   ├── __init__.py
│   └── clinical_agent.py  # Function-calling agent with safety checks
├── schemas/               # FHIR-style Pydantic models
│   ├── __init__.py
│   └── models.py          # Patient, Appointment, Insurance, etc.
├── tools/                 # Healthcare API tools
│   ├── __init__.py
│   └── healthcare_api.py  # Mock APIs with JSON schemas for function calling
├── audit_logging/         # Compliance audit logging
│   ├── __init__.py
│   └── audit_log.py       # Thread-safe logger
├── __init__.py
├── main.py                # CLI entry point
├── requirements.txt       # Dependencies list
└── README.md              # Full documentation
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd agentic
uv sync
```

### 2. Set Environment Variables

```bash
export HF_API_KEY="your-huggingface-api-key"
```

Get your API key from: https://huggingface.co/settings/tokens

### 3. Run the Agent

```bash
# Demo mode (works without API key)
uv run python main.py demo

# Full workflow execution
uv run python main.py workflow --patient "Ravi Kumar" --specialty cardiology

# Interactive mode (requires HF_API_KEY)
uv run python main.py interactive

# Dry-run mode (validate without executing)
uv run python main.py workflow --patient "Ravi Kumar" --specialty cardiology --dry-run
```

## 💡 Example Usage

### Natural Language Requests
```
"Schedule a cardiology follow-up for patient Ravi Kumar next week"
"Check insurance eligibility for patient P001"
"Find available dermatology appointments"
"Search for patient Sarah Johnson"
```

### Interactive Commands
```
help                    - Show available commands
search <name>           - Search for a patient
insurance <patient_id>  - Check insurance eligibility
slots <specialty>       - Find available slots
book <patient_id> <slot_id> - Book an appointment
workflow                - Run complete booking workflow
demo                    - Run demonstration
audit                   - Show audit log summary
dry-run on/off          - Toggle dry-run mode
quit                    - Exit
```

## 🔧 Function Schemas

The agent exposes these functions for LLM tool calling:

| Function | Required Params | Description |
|----------|----------------|-------------|
| `search_patient` | name OR patient_id | Search patient records |
| `check_insurance_eligibility` | patient_id | Verify insurance coverage |
| `find_available_slots` | specialty, start_date | Find appointment times |
| `book_appointment` | patient_id, slot_id | Create appointment |

## 🔒 Safety & Compliance

- **Safety Patterns**: Refuses requests for diagnosis, medication advice, or medical questions
- **Audit Logging**: All actions logged to `audit_logs/` with timestamps, parameters, and outcomes
- **Dry-Run Mode**: Validate workflows without executing changes
- **Structured Output**: Returns Pydantic models, not unstructured prose

## 📊 Mock Data

| Patient ID | Name | Insurance Status |
|------------|------|------------------|
| P001 | Ravi Kumar | Active ✅ |
| P002 | Sarah Johnson | Active ✅ |
| P003 | Michael Chen | Inactive ❌ |

## 📄 Dependencies

- `pydantic>=2.0.0` - Data validation
- `huggingface-hub>=0.20.0` - LLM API client
- `python-dotenv>=1.0.0` - Environment management

## 📝 License

MIT License