"""Module C: Human Availability Intelligence Service.

Analyzes human resource availability, derives staff scores,
and detects fatigue/overload conditions.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any
from uuid import UUID

from core.models import HumanResource, HumanShift, HumanStateEvent
from core.enums import HumanAvailabilityState, RiskLevel
from database.repository import RepositoryFactory


class HumanService:
    """Service for human resource availability analysis."""

    def __init__(self):
        self.human_repo = RepositoryFactory.human_repository()

    def log_human_state_event(
        self,
        human_id: UUID,
        zone_id: UUID,
        new_state: HumanAvailabilityState
    ) -> HumanStateEvent:
        """Log human availability state change."""
        human = self.human_repo.get_human_by_id(human_id)
        if not human:
            raise ValueError(f"Human {human_id} not found")

        event = HumanStateEvent(
            event_id=None,  # DB will assign
            human_id=human_id,
            zone_id=zone_id,
            previous_state=human.current_state,
            current_state=new_state,
            event_time=datetime.utcnow()
        )
        return self.human_repo.log_human_state_event(event)

    def compute_staff_score(self, zone_id: UUID) -> float:
        """
        Compute staff availability score (0-100) for zone.
        
        Score reflects:
        - Coverage ratio (staffing level vs. scheduled demand)
        - Skill distribution (critical roles covered)
        - Fatigue/overload indicators
        
        Returns: float 0-100
        """
        # PLACEHOLDER: Get active shifts and on-duty humans
        active_shifts = self.human_repo.get_active_shifts(zone_id, datetime.utcnow())
        available_humans = self.human_repo.count_available_humans(zone_id)

        if not active_shifts:
            # No scheduled staff = either good (off-hours) or bad (emergency)
            return 50.0 if available_humans == 0 else 75.0

        scheduled_staff = len(set(s.human_id for s in active_shifts))
        coverage_ratio = available_humans / max(scheduled_staff, 1)

        # Base score from coverage
        if coverage_ratio >= 1.0:
            score = 90.0
        elif coverage_ratio >= 0.75:
            score = 75.0
        elif coverage_ratio >= 0.5:
            score = 50.0
        else:
            score = 25.0

        # PLACEHOLDER: Check for critical skill gaps
        critical_skills = ["Surgeon", "Anesthesiologist"]
        skills_met = all(
            len(self.human_repo.get_humans_with_skill(zone_id, skill)) > 0
            for skill in critical_skills
        )

        if not skills_met:
            score = max(0, score - 20)  # Critical skill penalty

        # PLACEHOLDER: Detect fatigue (frequent state changes = overwork)
        state_events = self.human_repo.get_human_state_events(
            zone_id,
            datetime.utcnow() - timedelta(hours=8),
            datetime.utcnow()
        )
        event_count = len(state_events)
        if event_count > 10:  # Arbitrary threshold for overwork
            score = max(0, score - 15)

        return score

    def get_staff_coverage_ratio(self, zone_id: UUID) -> float:
        """
        Compute ratio of available staff to scheduled staff.
        
        Returns: float (0.0 = no staff, 1.0+ = overstaffed)
        """
        active_shifts = self.human_repo.get_active_shifts(zone_id, datetime.utcnow())
        available_humans = self.human_repo.count_available_humans(zone_id)

        scheduled_staff = len(set(s.human_id for s in active_shifts))
        if scheduled_staff == 0:
            return 0.0

        return available_humans / scheduled_staff

    def check_critical_skill_availability(
        self,
        zone_id: UUID,
        required_skills: List[str]
    ) -> Dict[str, bool]:
        """
        Check if required skills are available in zone.
        
        Returns: Dict mapping skill -> availability (True/False)
        """
        result = {}
        for skill in required_skills:
            humans = self.human_repo.get_humans_with_skill(zone_id, skill)
            result[skill] = len(humans) > 0
        return result

    def detect_fatigue_risk(self, human_id: UUID) -> RiskLevel:
        """
        Detect fatigue/overload risk based on state change frequency.
        
        High frequency of state changes = overwork.
        
        Returns: RiskLevel (LOW, MEDIUM, HIGH, CRITICAL)
        """
        # PLACEHOLDER: Get human's state events for last 8 hours
        # This is simplified; should track across all zones
        state_events = self.human_repo.get_human_state_events(
            None,  # All zones for this human
            datetime.utcnow() - timedelta(hours=8),
            datetime.utcnow()
        )

        change_count = len(state_events)

        if change_count < 3:
            return RiskLevel.LOW
        elif change_count < 8:
            return RiskLevel.MEDIUM
        elif change_count < 12:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL

    def get_available_humans(self, zone_id: UUID) -> List[HumanResource]:
        """Fetch all humans on duty in zone."""
        return self.human_repo.get_humans_by_zone(zone_id)

    def get_active_shifts(self, zone_id: UUID) -> List[HumanShift]:
        """Fetch currently active shifts in zone."""
        return self.human_repo.get_active_shifts(zone_id, datetime.utcnow())
