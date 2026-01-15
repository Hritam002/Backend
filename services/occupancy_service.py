"""Module A: Occupancy Intelligence Service.

Analyzes occupancy behavior, derives occupancy scores,
and detects unexpected presence.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any
from uuid import UUID

from core.models import OccupancyEvent, Occupant, Appointment
from core.enums import OccupancyEventType
from database.repository import RepositoryFactory


class OccupancyService:
    """Service for occupancy analysis."""

    def __init__(self):
        self.occupancy_repo = RepositoryFactory.occupancy_repository()
        self.appointment_repo = RepositoryFactory.appointment_repository()

    def log_occupancy_event(
        self,
        occupant_id: UUID,
        zone_id: UUID,
        event_type: OccupancyEventType,
        source: str,
        event_time: datetime
    ) -> OccupancyEvent:
        """
        Log occupancy event (person entering/exiting zone).
        
        This is the primary ingestion point for occupancy data.
        """
        event = OccupancyEvent(
            event_id=None,  # DB will assign
            occupant_id=occupant_id,
            zone_id=zone_id,
            event_type=event_type,
            event_time=event_time,
            source=source
        )
        return self.occupancy_repo.log_occupancy_event(event)

    def get_current_occupancy_count(self, zone_id: UUID) -> int:
        """
        Derive current occupancy count from event stream.
        
        Count = ENTRY events - EXIT events (most recent state).
        """
        return self.occupancy_repo.get_current_occupancy_count(zone_id)

    def compute_occupancy_score(self, zone_id: UUID) -> float:
        """
        Compute occupancy score (0-100) for zone.
        
        Score reflects:
        - How full is the zone relative to capacity
        - Occupancy stability
        - Match with scheduled appointments
        
        Returns: float 0-100
        """
        # PLACEHOLDER: Fetch occupancy events for zone (last 24h)
        events = self.occupancy_repo.get_occupancy_history(zone_id, hours=24)

        # PLACEHOLDER: Fetch current occupancy count
        current_count = self.occupancy_repo.get_current_occupancy_count(zone_id)

        # PLACEHOLDER: Fetch expected occupancy from schedules
        appointments = self.appointment_repo.get_appointments_for_zone(
            zone_id,
            datetime.utcnow(),
            datetime.utcnow() + timedelta(hours=4)
        )

        expected_occupancy = len(appointments) if appointments else 0

        # PLACEHOLDER: Rule-based scoring
        # If current matches expected: high score
        # If current exceeds expected: medium score (risk)
        # If current much lower: low score (underutilization)
        
        score = 50.0  # Default

        if expected_occupancy > 0:
            utilization_ratio = current_count / max(expected_occupancy, 1)
            if 0.8 <= utilization_ratio <= 1.2:
                score = 85.0
            elif utilization_ratio > 1.2:
                score = 60.0  # Overcrowded
            else:
                score = 40.0  # Underfilled
        else:
            # No scheduled occupancy expected
            if current_count == 0:
                score = 90.0
            else:
                score = 50.0  # Unexpected presence

        return score

    def get_occupancy_history(self, zone_id: UUID, hours: int = 24) -> List[OccupancyEvent]:
        """Fetch occupancy history."""
        return self.occupancy_repo.get_occupancy_history(zone_id, hours)

    def detect_unexpected_presence(self, zone_id: UUID) -> bool:
        """
        Detect if zone has occupants when no appointments scheduled.
        
        Returns: True if unexpected occupancy detected.
        """
        current_count = self.get_current_occupancy_count(zone_id)
        if current_count == 0:
            return False

        appointments = self.appointment_repo.get_appointments_for_zone(
            zone_id,
            datetime.utcnow(),
            datetime.utcnow() + timedelta(hours=4)
        )

        return len(appointments) == 0 and current_count > 0

    def get_idle_time_minutes(self, zone_id: UUID) -> int:
        """
        Calculate minutes since last occupancy event.
        
        Returns: Minutes since last ENTRY/EXIT event.
        """
        history = self.get_occupancy_history(zone_id, hours=1)
        if not history:
            return 0

        last_event = max(history, key=lambda e: e.event_time)
        elapsed = datetime.utcnow() - last_event.event_time
        return int(elapsed.total_seconds() / 60)
