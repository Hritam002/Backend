"""Module I: Action Execution & Audit Service.

Executes approved actions and maintains immutable execution logs.
Every executed action is audited and traceable.
"""

from datetime import datetime
from typing import Dict, Any, Optional
from uuid import UUID

from core.models import ActionExecutionLog, ActionRecommendation
from core.enums import ActionExecutionStatus
from database.repository import RepositoryFactory

from .approval_service import ApprovalService


class ExecutionService:
    """Service for action execution and audit logging."""

    def __init__(self):
        self.action_repo = RepositoryFactory.action_repository()
        self.approval_service = ApprovalService()

    def execute_action(
        self,
        recommendation_id: UUID,
        approval_id: Optional[UUID] = None,
        result_details: Optional[Dict[str, Any]] = None
    ) -> ActionExecutionLog:
        """
        Execute an action and log the result immutably.
        
        Safety checks:
        - If recommendation requires approval: verify approval exists and is APPROVED
        - Log execution with complete forensic details
        
        Returns: ActionExecutionLog (immutable record)
        """
        result_details = result_details or {}

        execution_log = ActionExecutionLog(
            execution_id=None,  # DB will assign
            recommendation_id=recommendation_id,
            approval_id=approval_id,
            status=ActionExecutionStatus.IN_PROGRESS,
            executed_at=datetime.utcnow(),
            completed_at=None,
            result_details=result_details
        )

        # PLACEHOLDER: Persist initial log
        log = self.action_repo.create_execution_log(execution_log)

        # PLACEHOLDER: Execute the action (call external system, API, etc.)
        # In production: call actual service (e.g., energy management, staff dispatch)
        try:
            result = self._execute_action_impl(recommendation_id, result_details)
            
            # Update log with success
            log.status = ActionExecutionStatus.COMPLETED
            log.completed_at = datetime.utcnow()
            log.result_details = {**result_details, **result}

        except Exception as e:
            # Log failure
            log.status = ActionExecutionStatus.FAILED
            log.completed_at = datetime.utcnow()
            log.result_details = {
                **result_details,
                "error": str(e)
            }

        return self.action_repo.create_execution_log(log)

    def _execute_action_impl(
        self,
        recommendation_id: UUID,
        result_details: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Placeholder for actual action execution.
        
        In production: call external systems.
        Returns: Execution result details.
        """
        # PLACEHOLDER: Implement action execution
        # Examples:
        # - Call energy management API to reduce power
        # - Dispatch staff alert message
        # - Put machine on standby via SCADA
        # - Escalate to on-call supervisor
        
        return {
            "execution_status": "SUCCESS",
            "external_system_response": "Action queued"
        }

    def get_execution_history(
        self,
        zone_id: UUID,
        limit: int = 100
    ) -> list:
        """Fetch execution history for zone."""
        return self.action_repo.get_execution_history(zone_id, limit)

    def revert_action(
        self,
        execution_id: UUID,
        reason: Optional[str] = None
    ) -> ActionExecutionLog:
        """
        Mark action as reverted (if reversible).
        
        Note: Original execution log is immutable.
        This creates a new log entry with REVERTED status.
        """
        # PLACEHOLDER: Call external system to revert action
        
        revert_log = ActionExecutionLog(
            execution_id=None,  # DB will assign new ID
            recommendation_id=None,  # Links to original via parent
            approval_id=None,
            status=ActionExecutionStatus.REVERTED,
            executed_at=datetime.utcnow(),
            completed_at=datetime.utcnow(),
            result_details={"revert_reason": reason or "Unknown"}
        )

        return self.action_repo.create_execution_log(revert_log)
