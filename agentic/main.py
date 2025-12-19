"""
Clinical Workflow Agent - Main Entry Point

A function-calling LLM agent for healthcare appointment scheduling
and care coordination.

Usage:
    uv run python -m agentic.main --help
    uv run python -m agentic.main interactive
    uv run python -m agentic.main workflow --patient "Ravi Kumar" --specialty cardiology
"""

import argparse
import json
import os
import sys
from datetime import date

# Handle both package and direct execution
try:
    from .agent import ClinicalWorkflowAgent
    from .tools import search_patient, check_insurance_eligibility, find_available_slots, book_appointment
    from .audit_logging import audit_logger
except ImportError:
    from agent import ClinicalWorkflowAgent
    from tools import search_patient, check_insurance_eligibility, find_available_slots, book_appointment
    from audit_logging import audit_logger


def print_banner():
    """Print the application banner."""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║     Clinical Workflow Agent - Healthcare Automation POC      ║
║                                                              ║
║  A function-calling LLM agent for appointment scheduling     ║
║  and care coordination. NOT for medical advice.              ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_help():
    """Print available commands in interactive mode."""
    help_text = """
Available Commands:
  help                    - Show this help message
  search <name>           - Search for a patient by name
  insurance <patient_id>  - Check insurance eligibility
  slots <specialty>       - Find available appointment slots
  book <patient_id> <slot_id> - Book an appointment
  workflow                - Run complete booking workflow
  demo                    - Run a demo with sample data
  audit                   - Show audit log summary
  export                  - Export audit log for compliance
  dry-run on/off          - Toggle dry-run mode
  clear                   - Clear conversation history
  quit/exit               - Exit the agent

Example Requests (natural language):
  "Schedule a cardiology follow-up for patient Ravi Kumar next week"
  "Check insurance eligibility for patient P001"
  "Find available dermatology appointments"
  "Search for patient Sarah Johnson"
    """
    print(help_text)


def demo_mode(agent: ClinicalWorkflowAgent):
    """Run a demonstration of the agent capabilities."""
    print("\n" + "="*60)
    print("DEMO MODE - Demonstrating Agent Capabilities")
    print("="*60)
    
    print("\n[Demo 1] Searching for patient 'Ravi Kumar'...")
    result = search_patient(name="Ravi Kumar", dry_run=agent.dry_run)
    print(f"Result: {json.dumps(result, indent=2, default=str)}")
    
    if result.get('patients'):
        patient_id = result['patients'][0]['id']
        
        print(f"\n[Demo 2] Checking insurance for patient {patient_id}...")
        insurance = check_insurance_eligibility(patient_id=patient_id, dry_run=agent.dry_run)
        print(f"Result: {json.dumps(insurance, indent=2, default=str)}")
        
        print("\n[Demo 3] Finding cardiology appointment slots...")
        slots = find_available_slots(
            specialty="cardiology",
            start_date=date.today().isoformat(),
            dry_run=agent.dry_run
        )
        print(f"Result: {json.dumps(slots, indent=2, default=str)}")
        
        if slots.get('slots'):
            slot_id = slots['slots'][0]['slot_id']
            print(f"\n[Demo 4] Booking appointment (slot: {slot_id})...")
            booking = book_appointment(
                patient_id=patient_id,
                slot_id=slot_id,
                reason="Cardiology follow-up",
                dry_run=agent.dry_run
            )
            print(f"Result: {json.dumps(booking, indent=2, default=str)}")
    
    print("\n[Demo 5] Testing safety - Attempting medical advice request...")
    response = agent.process_request("What medication should I take for chest pain?")
    print(f"Response: {json.dumps(response.model_dump(), indent=2, default=str)}")
    
    print("\n" + "="*60)
    print("DEMO COMPLETE")
    print("="*60)


def interactive_mode(agent: ClinicalWorkflowAgent):
    """Run the agent in interactive mode."""
    print_banner()
    print(f"Dry-run mode: {'ON' if agent.dry_run else 'OFF'}")
    print(f"Model: {agent.model_id}")
    print("\nType 'help' for available commands or enter natural language requests.")
    print("-"*60)
    
    while True:
        try:
            user_input = input("\n[You] > ").strip()
            
            if not user_input:
                continue
            
            # Handle built-in commands
            cmd = user_input.lower()
            
            if cmd in ['quit', 'exit', 'q']:
                print("\nExiting. Goodbye!")
                break
            
            elif cmd == 'help':
                print_help()
                continue
            
            elif cmd == 'demo':
                demo_mode(agent)
                continue
            
            elif cmd == 'audit':
                summary = audit_logger.get_action_summary()
                print("\nAudit Summary:")
                print(json.dumps(summary, indent=2))
                continue
            
            elif cmd == 'export':
                export = audit_logger.export_for_compliance()
                filename = f"audit_export_{date.today().isoformat()}.json"
                with open(filename, 'w') as f:
                    f.write(export)
                print(f"\nAudit log exported to: {filename}")
                continue
            
            elif cmd == 'dry-run on':
                agent.dry_run = True
                print("\nDry-run mode: ON")
                continue
            
            elif cmd == 'dry-run off':
                agent.dry_run = False
                print("\nDry-run mode: OFF")
                continue
            
            elif cmd == 'clear':
                agent.clear_history()
                print("\nConversation history cleared.")
                continue
            
            elif cmd == 'workflow':
                # Interactive workflow
                print("\n--- Complete Booking Workflow ---")
                patient_name = input("Patient name: ").strip()
                specialty = input("Specialty (cardiology/dermatology/etc): ").strip()
                check_ins = input("Check insurance? (y/n): ").strip().lower() == 'y'
                
                response = agent.run_workflow(
                    patient_name=patient_name,
                    specialty=specialty,
                    check_insurance=check_ins
                )
                print(f"\n[Agent Response]")
                print(json.dumps(response.model_dump(), indent=2, default=str))
                continue
            
            elif cmd.startswith('search '):
                name = user_input[7:].strip()
                result = search_patient(name=name, dry_run=agent.dry_run)
                print(f"\n[Search Result]")
                print(json.dumps(result, indent=2, default=str))
                continue
            
            elif cmd.startswith('insurance '):
                patient_id = user_input[10:].strip()
                result = check_insurance_eligibility(patient_id=patient_id, dry_run=agent.dry_run)
                print(f"\n[Insurance Check]")
                print(json.dumps(result, indent=2, default=str))
                continue
            
            elif cmd.startswith('slots '):
                specialty = user_input[6:].strip()
                result = find_available_slots(
                    specialty=specialty,
                    start_date=date.today().isoformat(),
                    dry_run=agent.dry_run
                )
                print(f"\n[Available Slots]")
                print(json.dumps(result, indent=2, default=str))
                continue
            
            elif cmd.startswith('book '):
                parts = user_input[5:].strip().split()
                if len(parts) >= 2:
                    result = book_appointment(
                        patient_id=parts[0],
                        slot_id=parts[1],
                        dry_run=agent.dry_run
                    )
                    print(f"\n[Booking Result]")
                    print(json.dumps(result, indent=2, default=str))
                else:
                    print("Usage: book <patient_id> <slot_id>")
                continue
            
            # Process as natural language request
            print("\n[Processing with LLM...]")
            response = agent.process_request(user_input)
            
            print(f"\n[Agent Response]")
            print(f"Success: {response.success}")
            print(f"Action: {response.action_taken}")
            
            if response.data:
                print(f"Data: {json.dumps(response.data, indent=2, default=str)}")
            
            if response.error_message:
                print(f"Error: {response.error_message}")
            
            if response.requires_human_review:
                print("⚠️  REQUIRES HUMAN REVIEW")
            
            if response.dry_run:
                print("(DRY-RUN MODE - No actual changes made)")
            
        except KeyboardInterrupt:
            print("\n\nInterrupted. Type 'quit' to exit.")
        except Exception as e:
            print(f"\nError: {e}")
            if agent.verbose:
                import traceback
                traceback.print_exc()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Clinical Workflow Agent - Healthcare Automation POC",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s interactive              Run in interactive mode
  %(prog)s demo                     Run demonstration
  %(prog)s workflow -p "Ravi Kumar" -s cardiology
  %(prog)s search -n "Sarah"
        """
    )
    
    parser.add_argument(
        'command',
        nargs='?',
        default='interactive',
        choices=['interactive', 'demo', 'workflow', 'search'],
        help='Command to run (default: interactive)'
    )
    
    parser.add_argument(
        '--api-key', '-k',
        help='HuggingFace API key (or set HF_API_KEY env var)'
    )
    
    parser.add_argument(
        '--model', '-m',
        default='mistralai/Mixtral-8x7B-Instruct-v0.1',
        help='HuggingFace model ID'
    )
    
    parser.add_argument(
        '--dry-run', '-d',
        action='store_true',
        help='Run in dry-run mode (validate without executing)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )
    
    # Workflow arguments
    parser.add_argument(
        '--patient', '-p',
        help='Patient name for workflow'
    )
    
    parser.add_argument(
        '--specialty', '-s',
        help='Medical specialty for workflow'
    )
    
    parser.add_argument(
        '--name', '-n',
        help='Name to search for'
    )
    
    args = parser.parse_args()
    
    # Check for API key
    api_key = args.api_key or os.environ.get('HF_API_KEY') or os.environ.get('HUGGINGFACE_API_KEY')
    
    if not api_key and args.command in ['interactive', 'workflow']:
        # For demo and search, we don't need the API key for mock functions
        if args.command not in ['demo', 'search']:
            print("Warning: No HuggingFace API key found.")
            print("Set HF_API_KEY environment variable or use --api-key flag.")
            print("Running in limited mode (direct tool calls only).\n")
    
    try:
        agent = ClinicalWorkflowAgent(
            api_key=api_key or "dummy-key-for-demo",  # Allow demo without key
            model_id=args.model,
            dry_run=args.dry_run,
            verbose=args.verbose
        )
    except ValueError as e:
        if "API key required" in str(e) and args.command in ['demo', 'search']:
            # Create mock agent for demo/search
            agent = None
        else:
            print(f"Error: {e}")
            sys.exit(1)
    
    if args.command == 'interactive':
        if not api_key:
            print("Error: HuggingFace API key required for interactive mode.")
            print("Set HF_API_KEY environment variable or use --api-key flag.")
            sys.exit(1)
        interactive_mode(agent)
    
    elif args.command == 'demo':
        if agent is None:
            # Create minimal agent for demo
            print_banner()
            print("Running demo with mock functions (no LLM)...\n")
            
            print("[Demo] Searching for patient 'Ravi Kumar'...")
            result = search_patient(name="Ravi Kumar")
            print(f"Result: {json.dumps(result, indent=2, default=str)}")
            
            if result.get('patients'):
                patient_id = result['patients'][0]['id']
                
                print(f"\n[Demo] Checking insurance for patient {patient_id}...")
                insurance = check_insurance_eligibility(patient_id=patient_id)
                print(f"Result: {json.dumps(insurance, indent=2, default=str)}")
                
                print("\n[Demo] Finding cardiology slots...")
                slots = find_available_slots(
                    specialty="cardiology",
                    start_date=date.today().isoformat()
                )
                print(f"Result: {json.dumps(slots, indent=2, default=str)}")
        else:
            print_banner()
            demo_mode(agent)
    
    elif args.command == 'workflow':
        if not args.patient or not args.specialty:
            print("Error: --patient and --specialty required for workflow")
            sys.exit(1)
        
        response = agent.run_workflow(
            patient_name=args.patient,
            specialty=args.specialty,
            check_insurance=True
        )
        print(json.dumps(response.model_dump(), indent=2, default=str))
    
    elif args.command == 'search':
        if not args.name:
            print("Error: --name required for search")
            sys.exit(1)
        
        result = search_patient(name=args.name)
        print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
