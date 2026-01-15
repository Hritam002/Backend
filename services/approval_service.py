"""Module H: Human-in-the-Loop Approval Service.

Manages action approval workflow.
No action executes without human authorization (where required).
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from core.models import ActionApproval, ActionRecommendation, HumanResource
from core.enums import ActionApprovalStatus
from database.repository import RepositoryFactory


class ApprovalService:
    """Service for action approval workflow."""

    def __init__(self):
        self.action_repo = RepositoryFactory.action_repository()
        self.human_repo = RepositoryFactory.human_repository()

    def request_approval(
        self,
        recommendation_id: UUID,
        human_id: UUID,
        notes: Optional[str] = None
    ) -> ActionApproval:
        """
        Create approval request for a recommendation.
        
        If recommendation.requires_approval=true, this must complete
        before execution is allowed.
        """
        # PLACEHOLDER: Verify human exists and is authorized
        human = self.human_repo.get_human_by_id(human_id)
        if not human:
            raise ValueError(f"Human {human_id} not found")

        approval = ActionApproval(
            approval_id=None,  # DB will assign
            recommendation_id=recommendation_id,
            human_id=human_id,
            status=ActionApprovalStatus.PENDING,
            approval_time=None,
            notes=notes
        )

        return self.action_repo.create_approval(approval)

    def approve_action(
        self,
        recommendation_id: UUID,
        human_id: UUID,
        notes: Optional[str] = None
    ) -> ActionApproval:
        """
        Approve an action (human authorization).
        
        Timestamp is mandatory and immutable.
        """
        approval = ActionApproval(
            approval_id=None,  # DB will assign
            recommendation_id=recommendation_id,
            human_id=human_id,
            status=ActionApprovalStatus.APPROVED,
            approval_time=datetime.utcnow(),
            notes=notes
        )

        return self.action_repo.create_approval(approval)

    def reject_action(
        self,
        recommendation_id: UUID,
        human_id: UUID,
        notes: Optional[str] = None
    ) -> ActionApproval:
        """Reject an action."""
        approval = ActionApproval(
            approval_id=None,  # DB will assign
            recommendation_id=recommendation_id,
            human_id=human_id,
            status=ActionApprovalStatus.REJECTED,
            approval_time=datetime.utcnow(),
            notes=notes
        )

        return self.action_repo.create_approval(approval)

    def get_approval_for_recommendation(
        self,
        recommendation_id: UUID
    ) -> Optional[ActionApproval]:
        """Fetch approval record for recommendation."""
        return self.action_repo.get_approval_for_recommendation(recommendation_id)

    def is_action_approved(self, recommendation_id: UUID) -> bool:
        """
        Check if action has valid approval.
        
        Returns: True if APPROVED status, False otherwise.
        """
        approval = self.get_approval_for_recommendation(recommendation_id)
        if not approval:
            return False
        return approval.status == ActionApprovalStatus.APPROVED
