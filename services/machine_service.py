"""Module B: Machine Readiness Intelligence Service.

Analyzes machine states, derives machine readiness scores,
and enforces safety constraints (life-support, redundancy).
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any
from uuid import UUID

from core.models import Machine, MachineStateEvent
from core.enums import MachineState, RiskLevel
from database.repository import RepositoryFactory


class MachineService:
    """Service for machine readiness analysis."""

    def __init__(self):
        self.machine_repo = RepositoryFactory.machine_repository()

    def log_machine_state_event(
        self,
        machine_id: UUID,
        zone_id: UUID,
        new_state: MachineState
    ) -> MachineStateEvent:
        """
        Log machine state transition event.
        
        Before accepting state transition, enforce safety rules:
        - Life-support machines cannot transition to non-READY states without approval
        - Redundancy group must maintain ≥1 READY machine
        """
        machine = self.machine_repo.get_machine_by_id(machine_id)
        if not machine:
            raise ValueError(f"Machine {machine_id} not found")

        # Safety check: life-support
        if machine.is_life_support and new_state != MachineState.READY:
            raise ValueError(
                f"Life-support machine {machine_id} cannot transition to {new_state.value}. "
                "Requires manual approval."
            )

        # Safety check: redundancy group
        if machine.redundancy_group:
            group_machines = self.machine_repo.get_redundancy_group_machines(
                machine.redundancy_group
            )
            ready_count = self.machine_repo.count_machines_in_state(
                zone_id, MachineState.READY
            )
            if ready_count <= 1 and new_state != MachineState.READY:
                raise ValueError(
                    f"Redundancy group '{machine.redundancy_group}' requires ≥1 READY machine. "
                    f"Cannot transition {machine_id} to {new_state.value}."
                )

        event = MachineStateEvent(
            event_id=None,  # DB will assign
            machine_id=machine_id,
            zone_id=zone_id,
            previous_state=machine.current_state,
            current_state=new_state,
            event_time=datetime.utcnow()
        )
        return self.machine_repo.log_machine_state_event(event)

    def compute_machine_score(self, zone_id: UUID) -> float:
        """
        Compute machine readiness score (0-100) for zone.
        
        Score reflects:
        - % of machines in READY state
        - State transition frequency (stability)
        - Life-support machine status
        
        Returns: float 0-100
        """
        machines = self.machine_repo.get_machines_by_zone(zone_id)
        if not machines:
            return 100.0  # No machines = ready

        ready_count = sum(1 for m in machines if m.current_state == MachineState.READY)
        total_count = len(machines)

        # PLACEHOLDER: Check for frequent state transitions (instability)
        events = self.machine_repo.get_machine_state_events(
            zone_id,
            datetime.utcnow() - timedelta(hours=1),
            datetime.utcnow()
        )
        transition_count = len(events)

        # Base score: % ready
        readiness_ratio = ready_count / total_count
        score = readiness_ratio * 100.0

        # Penalty for instability (frequent transitions)
        if transition_count > 10:  # Arbitrary threshold
            score = max(0, score - 20)

        # Bonus: life-support all ready
        life_support_machines = self.machine_repo.get_life_support_machines(zone_id)
        life_support_ready = all(m.current_state == MachineState.READY for m in life_support_machines)
        if life_support_ready:
            score = min(100, score + 5)

        return score

    def get_machines_by_zone(self, zone_id: UUID) -> List[Machine]:
        """Fetch all machines in zone."""
        return self.machine_repo.get_machines_by_zone(zone_id)

    def get_machine_state_events(
        self,
        zone_id: UUID,
        start_time: datetime,
        end_time: datetime
    ) -> List[MachineStateEvent]:
        """Fetch machine state events in time range."""
        return self.machine_repo.get_machine_state_events(zone_id, start_time, end_time)

    def assess_redundancy_health(self, redundancy_group: str) -> bool:
        """
        Assess if redundancy group is healthy (≥2 READY machines).
        
        Returns: True if group is healthy.
        """
        machines = self.machine_repo.get_redundancy_group_machines(redundancy_group)
        ready_count = sum(1 for m in machines if m.current_state == MachineState.READY)
        return ready_count >= 2

    def check_life_support_status(self, zone_id: UUID) -> bool:
        """
        Check if all life-support machines are READY.
        
        Returns: True if all life-support machines are ready.
        """
        life_support_machines = self.machine_repo.get_life_support_machines(zone_id)
        return all(m.current_state == MachineState.READY for m in life_support_machines)

    def get_machine_stability_risk(self, zone_id: UUID) -> RiskLevel:
        """
        Assess machine stability risk based on state transition frequency.
        
        Returns: RiskLevel (LOW, MEDIUM, HIGH, CRITICAL)
        """
        events = self.machine_repo.get_machine_state_events(
            zone_id,
            datetime.utcnow() - timedelta(hours=1),
            datetime.utcnow()
        )

        transition_count = len(events)

        if transition_count < 3:
            return RiskLevel.LOW
        elif transition_count < 8:
            return RiskLevel.MEDIUM
        elif transition_count < 15:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL
