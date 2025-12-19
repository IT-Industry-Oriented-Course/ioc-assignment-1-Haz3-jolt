"""
Audit Logging for Clinical Workflow Agent.
Provides comprehensive logging for compliance and auditability.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, asdict
import threading


@dataclass
class AuditEntry:
    """Single audit log entry."""
    timestamp: str
    action: str
    parameters: Dict[str, Any]
    dry_run: bool
    success: bool
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    error_message: Optional[str] = None
    duration_ms: Optional[float] = None


class AuditLogger:
    """
    Thread-safe audit logger for healthcare compliance.
    Logs all agent actions with full parameters for audit trail.
    """
    
    def __init__(self, log_dir: Optional[str] = None, session_id: Optional[str] = None):
        self.session_id = session_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_dir = Path(log_dir) if log_dir else Path.cwd() / "audit_logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        self._lock = threading.Lock()
        self._entries: List[AuditEntry] = []
        
        # Set up file logging
        self.log_file = self.log_dir / f"audit_{self.session_id}.json"
        
        # Set up Python logging
        self._setup_logging()
        
    def _setup_logging(self):
        """Configure Python logging."""
        self.logger = logging.getLogger(f"audit_{self.session_id}")
        self.logger.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_format = logging.Formatter(
            '%(asctime)s - AUDIT - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_format)
        
        # File handler
        file_handler = logging.FileHandler(
            self.log_dir / f"audit_{self.session_id}.log"
        )
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(file_format)
        
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)
    
    def log_action(
        self,
        action: str,
        parameters: Dict[str, Any],
        dry_run: bool = False,
        success: bool = True,
        user_id: Optional[str] = None,
        duration_ms: Optional[float] = None
    ) -> AuditEntry:
        """
        Log an action for audit purposes.
        
        Args:
            action: Name of the action being performed
            parameters: Dictionary of parameters used
            dry_run: Whether this is a dry run
            success: Whether the action succeeded
            user_id: Optional user identifier
            duration_ms: Optional duration in milliseconds
            
        Returns:
            The created AuditEntry
        """
        entry = AuditEntry(
            timestamp=datetime.now().isoformat(),
            action=action,
            parameters=self._sanitize_parameters(parameters),
            dry_run=dry_run,
            success=success,
            user_id=user_id,
            session_id=self.session_id,
            duration_ms=duration_ms
        )
        
        with self._lock:
            self._entries.append(entry)
            self._write_to_file(entry)
        
        # Log to Python logger
        mode = "[DRY-RUN]" if dry_run else "[EXECUTE]"
        status = "SUCCESS" if success else "FAILED"
        self.logger.info(f"{mode} {action} - {status} - Params: {parameters}")
        
        return entry
    
    def log_error(
        self,
        action: str,
        error: str,
        parameters: Optional[Dict[str, Any]] = None,
        user_id: Optional[str] = None
    ) -> AuditEntry:
        """Log an error event."""
        entry = AuditEntry(
            timestamp=datetime.now().isoformat(),
            action=action,
            parameters=self._sanitize_parameters(parameters or {}),
            dry_run=False,
            success=False,
            user_id=user_id,
            session_id=self.session_id,
            error_message=error
        )
        
        with self._lock:
            self._entries.append(entry)
            self._write_to_file(entry)
        
        self.logger.error(f"ERROR in {action}: {error}")
        
        return entry
    
    def log_agent_decision(
        self,
        user_input: str,
        decision: str,
        tools_selected: List[str],
        reasoning: Optional[str] = None
    ):
        """Log agent's decision-making process."""
        self.log_action(
            action="agent_decision",
            parameters={
                "user_input": user_input[:500],  # Truncate for logging
                "decision": decision,
                "tools_selected": tools_selected,
                "reasoning": reasoning
            },
            success=True
        )
    
    def log_safety_refusal(
        self,
        user_input: str,
        reason: str
    ):
        """Log when agent refuses to act for safety reasons."""
        self.log_action(
            action="safety_refusal",
            parameters={
                "user_input": user_input[:500],
                "refusal_reason": reason
            },
            success=True  # Refusal is a successful safety action
        )
        self.logger.warning(f"SAFETY REFUSAL: {reason}")
    
    def _sanitize_parameters(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize parameters for logging (remove sensitive data)."""
        # In production, would mask PHI/PII
        sanitized = {}
        for key, value in params.items():
            if key.lower() in ['password', 'token', 'secret', 'api_key']:
                sanitized[key] = '***REDACTED***'
            else:
                sanitized[key] = value
        return sanitized
    
    def _write_to_file(self, entry: AuditEntry):
        """Write entry to JSON log file."""
        try:
            # Read existing entries
            entries = []
            if self.log_file.exists():
                with open(self.log_file, 'r') as f:
                    entries = json.load(f)
            
            # Add new entry
            entries.append(asdict(entry))
            
            # Write back
            with open(self.log_file, 'w') as f:
                json.dump(entries, f, indent=2, default=str)
        except Exception as e:
            self.logger.error(f"Failed to write audit log: {e}")
    
    def get_session_log(self) -> List[Dict[str, Any]]:
        """Get all entries for current session."""
        with self._lock:
            return [asdict(entry) for entry in self._entries]
    
    def get_action_summary(self) -> Dict[str, int]:
        """Get summary of actions taken in this session."""
        with self._lock:
            summary = {}
            for entry in self._entries:
                action = entry.action
                if action not in summary:
                    summary[action] = 0
                summary[action] += 1
            return summary
    
    def export_for_compliance(self) -> str:
        """Export full audit log in compliance format."""
        with self._lock:
            return json.dumps({
                "session_id": self.session_id,
                "export_timestamp": datetime.now().isoformat(),
                "total_actions": len(self._entries),
                "entries": [asdict(e) for e in self._entries]
            }, indent=2, default=str)


# Global audit logger instance
audit_logger = AuditLogger()
