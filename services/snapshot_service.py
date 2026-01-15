"""Module E: Zone Readiness Snapshot Engine Service.

Computes and persists immutable zone readiness snapshots.
Serves as input to AI predictions and action recommendations.
"""

import logging
from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID

from core.models import ZoneReadinessSnapshot
from core.enums import ZoneReadinessLevel, RiskLevel
from database.repository import RepositoryFactory

logger = logging.getLogger(__name__)


class SnapshotService:
    """Service for computing zone readiness snapshots."""

    def __init__(self):
        """Initialize snapshot service with repositories and dependencies.
        
        Uses lazy imports to avoid circular dependencies.
        """
        self.snapshot_repo = RepositoryFactory.snapshot_repository()
        # Lazy import to avoid circular dependencies
        from .occupancy_service import OccupancyService
        from .machine_service import MachineService
        from .human_service import HumanService
        
        self.occupancy_service = OccupancyService()
        self.machine_service = MachineService()
        self.human_service = HumanService()

    def compute_and_save_snapshot(self, zone_id: UUID) -> ZoneReadinessSnapshot:
        """
        Compute zone readiness snapshot and persist immutably.
        
        Aggregates:
        - machine_score from Module B
        - staff_score from Module C
        - occupancy_score from Module A
        - deterministic risk_level
        
        Returns: Created ZoneReadinessSnapshot
        """
        machine_score = self.machine_service.compute_machine_score(zone_id)
        staff_score = self.human_service.compute_staff_score(zone_id)
        occupancy_score = self.occupancy_service.compute_occupancy_score(zone_id)

        # Determine risk level from component scores
        risk_level = self._derive_risk_level(
            machine_score, staff_score, occupancy_score
        )

        # Determine readiness level from risk
        readiness_level = self._derive_readiness_level(risk_level)

        snapshot = ZoneReadinessSnapshot(
            snapshot_id=None,  # DB will assign
            zone_id=zone_id,
            machine_score=machine_score,
            staff_score=staff_score,
            occupancy_score=occupancy_score,
            risk_level=risk_level,
            readiness_level=readiness_level,
            metadata={
                "machine_stability": str(self.machine_service.get_machine_stability_risk(zone_id)),
                "staff_coverage": self.human_service.get_staff_coverage_ratio(zone_id),
            }
        )

        return self.snapshot_repo.create_snapshot(snapshot)

    def _derive_risk_level(
        self,
        machine_score: float,
        staff_score: float,
        occupancy_score: float
    ) -> RiskLevel:
        """
        Deterministic rule engine: convert component scores to risk level.
        
        Returns: RiskLevel
        """
        avg_score = (machine_score + staff_score + occupancy_score) / 3

        if avg_score >= 85:
            return RiskLevel.LOW
        elif avg_score >= 70:
            return RiskLevel.MEDIUM
        elif avg_score >= 50:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL

    def _derive_readiness_level(self, risk_level: RiskLevel) -> ZoneReadinessLevel:
        """
        Convert risk level to readiness level.
        
        Returns: ZoneReadinessLevel
        """
        if risk_level == RiskLevel.LOW:
            return ZoneReadinessLevel.READY
        elif risk_level == RiskLevel.MEDIUM:
            return ZoneReadinessLevel.DEGRADED
        else:
            return ZoneReadinessLevel.NOT_READY

    def get_latest_snapshot(self, zone_id: UUID) -> Optional[ZoneReadinessSnapshot]:
        """Fetch most recent snapshot for zone."""
        return self.snapshot_repo.get_latest_snapshot(zone_id)

    def get_snapshot_history(
        self,
        zone_id: UUID,
        hours: int = 24
    ) -> List[ZoneReadinessSnapshot]:
        """Fetch snapshot history for zone.
        
        Args:
            zone_id: ID of zone to query
            hours: Number of hours to look back (default: 24)
            
        Returns:
            List of snapshots ordered by creation time (newest first)
        """
        start_time = datetime.utcnow() - timedelta(hours=hours)
        end_time = datetime.utcnow()
        return self.snapshot_repo.get_snapshot_history(zone_id, start_time, end_time)
