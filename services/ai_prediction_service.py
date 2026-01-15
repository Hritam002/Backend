"""Module F: AI Prediction Layer Service.

Uses snapshots to predict zone readiness.
AI augments decisions but never executes actions.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from uuid import UUID

from core.models import AIPrediction, ZoneReadinessSnapshot
from core.enums import ZoneReadinessLevel, PredictionConfidenceLevel
from database.repository import RepositoryFactory


class AIPredictionService:
    """Service for AI-driven zone readiness predictions."""

    def __init__(self, model_version: str = "v1.0"):
        self.prediction_repo = RepositoryFactory.prediction_repository()
        self.snapshot_repo = RepositoryFactory.snapshot_repository()
        self.model_version = model_version

    def predict_zone_readiness(
        self,
        zone_id: UUID,
        lookahead_hours: int = 4
    ) -> AIPrediction:
        """
        Predict zone readiness using latest snapshot and historical data.
        
        Inputs (ONLY from database):
        - Latest ZONE_READINESS_SNAPSHOT
        - Historical snapshots (past 24h)
        - Schedule overlap windows
        
        Outputs:
        - predicted_state (READY / DEGRADED / NOT_READY)
        - confidence
        
        Note: AI never executes actions. It only evaluates zones.
        
        Returns: AIPrediction record
        """
        # PLACEHOLDER: Fetch latest snapshot
        latest_snapshot = self.snapshot_repo.get_latest_snapshot(zone_id)
        if not latest_snapshot:
            raise ValueError(f"No snapshot found for zone {zone_id}")

        # PLACEHOLDER: Fetch historical snapshots
        history = self.snapshot_repo.get_snapshot_history(
            zone_id,
            datetime.utcnow() - timedelta(hours=24),
            datetime.utcnow()
        )

        # PLACEHOLDER: Simple trend-based prediction
        # In production: use ML model, neural network, etc.
        predicted_state, confidence = self._predict_state(
            latest_snapshot, history, lookahead_hours
        )

        prediction = AIPrediction(
            prediction_id=None,  # DB will assign
            zone_id=zone_id,
            snapshot_id=latest_snapshot.snapshot_id,
            predicted_state=predicted_state,
            confidence=confidence,
            confidence_score=self._confidence_to_score(confidence),
            model_version=self.model_version,
            metadata={
                "lookahead_hours": lookahead_hours,
                "history_samples": len(history),
                "algorithm": "trend-based"
            }
        )

        return self.prediction_repo.create_prediction(prediction)

    def _predict_state(
        self,
        latest_snapshot: ZoneReadinessSnapshot,
        history: List[ZoneReadinessSnapshot],
        lookahead_hours: int
    ) -> tuple[ZoneReadinessLevel, PredictionConfidenceLevel]:
        """
        AI prediction logic (PLACEHOLDER for ML model).
        
        Returns: (predicted_state, confidence_level)
        """
        # PLACEHOLDER: Extract features
        latest_avg_score = (
            latest_snapshot.machine_score +
            latest_snapshot.staff_score +
            latest_snapshot.occupancy_score
        ) / 3

        # PLACEHOLDER: Compute trend
        if history:
            oldest_avg = (
                history[0].machine_score +
                history[0].staff_score +
                history[0].occupancy_score
            ) / 3
            trend = latest_avg_score - oldest_avg
        else:
            trend = 0

        # PLACEHOLDER: Naive rule-based prediction
        # In production: use trained ML model
        if latest_avg_score >= 80:
            predicted_state = ZoneReadinessLevel.READY
            confidence = PredictionConfidenceLevel.HIGH
        elif latest_avg_score >= 60:
            if trend < -5:  # Declining
                predicted_state = ZoneReadinessLevel.NOT_READY
                confidence = PredictionConfidenceLevel.MEDIUM
            else:
                predicted_state = ZoneReadinessLevel.DEGRADED
                confidence = PredictionConfidenceLevel.MEDIUM
        else:
            predicted_state = ZoneReadinessLevel.NOT_READY
            confidence = PredictionConfidenceLevel.HIGH

        return predicted_state, confidence

    def _confidence_to_score(self, confidence: PredictionConfidenceLevel) -> float:
        """Convert confidence level to numeric score (0-1.0)."""
        mapping = {
            PredictionConfidenceLevel.HIGH: 0.9,
            PredictionConfidenceLevel.MEDIUM: 0.7,
            PredictionConfidenceLevel.LOW: 0.5
        }
        return mapping.get(confidence, 0.5)

    def get_latest_prediction(self, zone_id: UUID) -> Optional[AIPrediction]:
        """Fetch most recent prediction for zone."""
        return self.prediction_repo.get_latest_prediction(zone_id)

    def get_prediction_history(
        self,
        zone_id: UUID,
        limit: int = 10
    ) -> List[AIPrediction]:
        """Fetch recent predictions."""
        return self.prediction_repo.get_prediction_history(zone_id, limit)
