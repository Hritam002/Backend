"""Module G: Action Recommendation Engine Service.

Generates safe, auditable action recommendations based on readiness assessment.
Enforces schema-driven safety constraints.
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from core.models import ActionRecommendation, AIPrediction, ZoneReadinessSnapshot
from core.enums import ActionType, RiskLevel, ZoneReadinessLevel
from database.repository import RepositoryFactory

from .snapshot_service import SnapshotService
from .ai_prediction_service import AIPredictionService


class RecommendationService:
    """Service for generating action recommendations."""

    def __init__(self):
        self.action_repo = RepositoryFactory.action_repository()
        self.snapshot_service = SnapshotService()
        self.ai_prediction_service = AIPredictionService()

    def generate_recommendations(self, zone_id: UUID) -> List[ActionRecommendation]:
        """
        Generate action recommendations based on:
        - Risk level exceeds threshold
        - AI predicts degradation
        - Policy violations detected
        
        Returns: List of ActionRecommendation
        """
        recommendations = []

        # PLACEHOLDER: Fetch latest snapshot and prediction
        snapshot = self.snapshot_service.get_latest_snapshot(zone_id)
        prediction = self.ai_prediction_service.get_latest_prediction(zone_id)

        if not snapshot:
            return recommendations

        # Rule 1: Risk level triggers
        if snapshot.risk_level == RiskLevel.CRITICAL:
            rec = self._create_recommendation(
                zone_id,
                ActionType.ESCALATION_REQUIRED,
                requires_approval=True,
                severity=RiskLevel.CRITICAL,
                description="Zone at CRITICAL risk level. Escalation required."
            )
            recommendations.append(rec)

        if snapshot.risk_level == RiskLevel.HIGH:
            # Recommend energy reduction or staffing alert
            if snapshot.machine_score < 60:
                rec = self._create_recommendation(
                    zone_id,
                    ActionType.MACHINE_STANDBY,
                    requires_approval=True,
                    severity=RiskLevel.HIGH,
                    description="Low machine readiness score. Consider standby mode."
                )
                recommendations.append(rec)

            if snapshot.staff_score < 60:
                rec = self._create_recommendation(
                    zone_id,
                    ActionType.STAFF_ALERT,
                    requires_approval=False,  # Alert doesn't require approval
                    severity=RiskLevel.HIGH,
                    description="Staff coverage below threshold. Alert dispatch."
                )
                recommendations.append(rec)

        # Rule 2: AI predicts degradation
        if prediction and prediction.predicted_state == ZoneReadinessLevel.NOT_READY:
            rec = self._create_recommendation(
                zone_id,
                ActionType.ENERGY_REDUCTION,
                requires_approval=True,
                severity=RiskLevel.HIGH,
                description=f"AI predicts NOT_READY (confidence={prediction.confidence.value}). "
                           "Proactive energy reduction recommended.",
                triggered_by_prediction=prediction.prediction_id
            )
            recommendations.append(rec)

        return recommendations

    def _create_recommendation(
        self,
        zone_id: UUID,
        action_type: ActionType,
        requires_approval: bool,
        severity: RiskLevel,
        description: str,
        triggered_by_prediction: Optional[UUID] = None
    ) -> ActionRecommendation:
        """Create and persist action recommendation."""
        recommendation = ActionRecommendation(
            recommendation_id=None,  # DB will assign
            zone_id=zone_id,
            action_type=action_type,
            requires_approval=requires_approval,
            severity=severity,
            description=description,
            triggered_by_prediction=triggered_by_prediction
        )
        return self.action_repo.create_recommendation(recommendation)

    def get_pending_recommendations(self, zone_id: UUID) -> List[ActionRecommendation]:
        """Fetch unexecuted recommendations."""
        return self.action_repo.get_pending_recommendations(zone_id)
