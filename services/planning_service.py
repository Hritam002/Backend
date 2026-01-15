"""Module D: Planning & Intent Layer Service.

Manages clinical schedules and appointments.
Separates "what should happen" from "what is happening".
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any
from uuid import UUID

from core.models import Appointment, ClinicalSchedule
from database.repository import RepositoryFactory


class PlanningService:
    """Service for managing schedules and appointments."""

    def __init__(self):
        self.appointment_repo = RepositoryFactory.appointment_repository()

    def create_appointment(
        self,
        zone_id: UUID,
        occupant_id: Optional[UUID],
        appointment_type: str,
        scheduled_start: datetime,
        scheduled_end: datetime
    ) -> Appointment:
        """Create appointment (intent for occupancy)."""
        appointment = Appointment(
            appointment_id=None,  # DB will assign
            zone_id=zone_id,
            occupant_id=occupant_id,
            appointment_type=appointment_type,
            scheduled_start=scheduled_start,
            scheduled_end=scheduled_end
        )
        return self.appointment_repo.create_appointment(appointment)

    def get_appointments_for_zone(
        self,
        zone_id: UUID,
        start_time: datetime,
        end_time: datetime
    ) -> List[Appointment]:
        """Fetch appointments in time range."""
        return self.appointment_repo.get_appointments_for_zone(zone_id, start_time, end_time)

    def get_expected_occupancy(self, zone_id: UUID, at_time: datetime) -> int:
        """
        Determine expected occupancy at given time.
        
        Returns: Count of scheduled appointments at time.
        """
        appointments = self.appointment_repo.get_appointments_for_zone(
            zone_id,
            at_time - timedelta(minutes=15),  # Slight buffer
            at_time + timedelta(minutes=15)
        )
        return len(appointments)

    def create_clinical_schedule(
        self,
        zone_id: UUID,
        name: str,
        scheduled_date: datetime,
        expected_occupancy: int,
        critical_resources: List[str]
    ) -> ClinicalSchedule:
        """Create high-level clinical schedule."""
        schedule = ClinicalSchedule(
            schedule_id=None,  # DB will assign
            zone_id=zone_id,
            name=name,
            scheduled_date=scheduled_date,
            expected_occupancy=expected_occupancy,
            critical_resources=critical_resources
        )
        return self.appointment_repo.create_schedule(schedule)

    def get_schedules_for_zone(
        self,
        zone_id: UUID,
        start_date: datetime,
        end_date: datetime
    ) -> List[ClinicalSchedule]:
        """Fetch clinical schedules."""
        return self.appointment_repo.get_schedules_for_zone(zone_id, start_date, end_date)

    def detect_plan_execution_mismatch(
        self,
        zone_id: UUID,
        actual_occupancy: int,
        at_time: datetime
    ) -> bool:
        """
        Detect mismatch between planned and actual occupancy.
        
        Plan mismatch = risk indicator.
        
        Returns: True if mismatch detected.
        """
        expected = self.get_expected_occupancy(zone_id, at_time)
        # Tolerance: ±1 person
        return abs(actual_occupancy - expected) > 1
