"""Domain model classes for ZRAOS - immutable data transfer objects.

Design:
    - All models are immutable (frozen=True) to prevent accidental mutations
    - Created from database queries, used throughout service layer
    - __post_init__ validation ensures data integrity
    - All timestamps in UTC
    - All IDs are UUIDs (unique, distributed)
    
Pattern:
    Models are "anemic" - they carry data, validation happens on creation.
    This follows domain-driven design pattern where domain objects are
    created from repository queries and passed through service layers.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from .enums import (
    OccupancyEventType, MachineState, HumanAvailabilityState,
    ZoneReadinessLevel, RiskLevel, ActionType, ActionApprovalStatus,
    ActionExecutionStatus, PredictionConfidenceLevel
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Zone:
    """Zone aggregate root - immutable after creation.
    
    Represents a physical or logical zone in the system. Zones can be
    hierarchical (e.g., Hospital > Floor > Room).
    
    Attributes:
        zone_id: Unique zone identifier
        name: Human-readable zone name
        parent_zone_id: For hierarchical zones, ID of parent
        path: Hierarchical path for efficient querying (e.g., "H1/F2/R301")
        created_at: UTC timestamp of creation
        updated_at: UTC timestamp of last update
        is_active: Soft delete flag
    """
    zone_id: UUID
    name: str
    parent_zone_id: Optional[UUID] = None
    path: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    is_active: bool = True
    
    def __post_init__(self) -> None:
        """Validate zone data on creation."""
        if not self.name or not self.name.strip():
            raise ValueError("Zone name cannot be empty")
        if self.zone_id is None:
            raise ValueError("Zone ID cannot be None")


@dataclass(frozen=True)
class OccupancyEvent:
    """Event: occupant entering/exiting a zone - immutable event.
    
    These events are immutable records used for audit trail and
    occupancy calculation.
    
    Attributes:
        event_id: Unique event identifier
        occupant_id: Who entered/exited
        zone_id: Which zone
        event_type: Entry or exit
        event_time: When the event occurred (may differ from created_at)
        source: How event was detected (RFID, MANUAL, SENSOR, etc.)
        created_at: When event was recorded in system
    """
    event_id: UUID
    occupant_id: UUID
    zone_id: UUID
    event_type: OccupancyEventType
    event_time: datetime
    source: OccupancySource
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self) -> None:
        """Validate occupancy event."""
        if self.event_id is None:
            raise ValueError("Event ID cannot be None")
        if self.occupant_id is None:
            raise ValueError("Occupant ID cannot be None")


@dataclass(frozen=True)
class Occupant:
    """Occupant (person) in the system - immutable profile.
    
    Attributes:
        occupant_id: Unique person identifier
        name: Person's name
        role: Person's role (Doctor, Nurse, Patient, Visitor, etc.)
        created_at: When record was created
        is_active: Soft delete flag
    """
    occupant_id: UUID
    name: str
    role: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    is_active: bool = True
    
    def __post_init__(self) -> None:
        """Validate occupant data."""
        if not self.name or not self.name.strip():
            raise ValueError("Occupant name cannot be empty")
        if not self.role or not self.role.strip():
            raise ValueError("Occupant role cannot be empty")


@dataclass(frozen=True)
class MachineStateEvent:
    """Event: machine state transition - immutable event.
    
    Attributes:
        event_id: Unique event identifier
        machine_id: Which machine
        zone_id: Which zone contains machine
        previous_state: State before transition
        current_state: State after transition
        event_time: When transition occurred
        created_at: When event was recorded
    """
    event_id: UUID
    machine_id: UUID
    zone_id: UUID
    previous_state: MachineState
    current_state: MachineState
    event_time: datetime
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self) -> None:
        """Validate machine state event."""
        if self.event_id is None or self.machine_id is None:
            raise ValueError("Event ID and Machine ID cannot be None")


@dataclass(frozen=True)
class Machine:
    """Medical/operational machine in a zone - immutable profile.
    
    Attributes:
        machine_id: Unique machine identifier
        zone_id: Zone where machine is located
        name: Machine name/model
        is_life_support: Whether machine is critical for life support
        redundancy_group: Group name if part of redundant system
        current_state: Current operational state
        created_at: When record was created
        updated_at: When record was last updated
        is_active: Soft delete flag
    """
    machine_id: UUID
    zone_id: UUID
    name: str
    is_life_support: bool = False
    redundancy_group: Optional[str] = None
    current_state: MachineState = MachineState.READY
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    is_active: bool = True
    
    def __post_init__(self) -> None:
        """Validate machine data."""
        if not self.name or not self.name.strip():
            raise ValueError("Machine name cannot be empty")


@dataclass(frozen=True)
class HumanShift:
    """Human resource work shift - immutable schedule.
    
    Attributes:
        shift_id: Unique shift identifier
        human_id: Which human
        zone_id: Zone where shift applies
        shift_start: Start of shift (UTC)
        shift_end: End of shift (UTC)
        skill_tags: List of skills applicable to this shift
        created_at: When record was created
    """
    shift_id: UUID
    human_id: UUID
    zone_id: UUID
    shift_start: datetime
    shift_end: datetime
    skill_tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self) -> None:
        """Validate shift data."""
        if self.shift_start >= self.shift_end:
            raise ValueError("Shift start must be before shift end")


@dataclass(frozen=True)
class HumanStateEvent:
    """Event: human availability state change - immutable event.
    
    Attributes:
        event_id: Unique event identifier
        human_id: Which human
        zone_id: Zone where state applies
        previous_state: Availability state before change
        current_state: Availability state after change
        event_time: When change occurred
        created_at: When event was recorded
    """
    event_id: UUID
    human_id: UUID
    zone_id: UUID
    previous_state: HumanAvailabilityState
    current_state: HumanAvailabilityState
    event_time: datetime
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class HumanResource:
    """Human resource (staff member) - immutable profile.
    
    Attributes:
        human_id: Unique staff member identifier
        name: Person's name
        role: Job role (Doctor, Nurse, Technician, etc.)
        skills: List of skills/certifications
        current_state: Current availability state
        created_at: When record was created
        updated_at: When record was last updated
        is_active: Soft delete flag
    """
    human_id: UUID
    name: str
    role: str
    skills: List[str] = field(default_factory=list)
    current_state: HumanAvailabilityState = HumanAvailabilityState.OFF_DUTY
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    is_active: bool = True
    
    def __post_init__(self) -> None:
        """Validate human resource data."""
        if not self.name or not self.name.strip():
            raise ValueError("Human name cannot be empty")
        if not self.role or not self.role.strip():
            raise ValueError("Human role cannot be empty")


@dataclass(frozen=True)
class Appointment:
    """Scheduled appointment (intent for occupancy) - immutable record.
    
    Appointments represent planned occupancy, used in planning module.
    
    Attributes:
        appointment_id: Unique appointment identifier
        zone_id: Zone where appointment takes place
        occupant_id: Person with appointment (may be None for future unknown)
        appointment_type: Type of appointment (Procedure, Consultation, etc.)
        scheduled_start: Planned start time (UTC)
        scheduled_end: Planned end time (UTC)
        created_at: When record was created
        is_active: Soft delete flag
    """
    appointment_id: UUID
    zone_id: UUID
    occupant_id: Optional[UUID] = None
    appointment_type: str = ""
    scheduled_start: datetime = field(default_factory=datetime.utcnow)
    scheduled_end: datetime = field(default_factory=datetime.utcnow)
    created_at: datetime = field(default_factory=datetime.utcnow)
    is_active: bool = True
    
    def __post_init__(self) -> None:
        """Validate appointment data."""
        if self.scheduled_start >= self.scheduled_end:
            raise ValueError("Scheduled start must be before scheduled end")


@dataclass(frozen=True)
class ClinicalSchedule:
    """High-level clinical schedule (planning intent) - immutable record.
    
    Attributes:
        schedule_id: Unique schedule identifier
        zone_id: Zone this schedule applies to
        name: Schedule name/description
        scheduled_date: Date of schedule (UTC)
        expected_occupancy: Expected number of occupants
        critical_resources: List of critical resources needed
        created_at: When record was created
    """
    schedule_id: UUID
    zone_id: UUID
    name: str
    scheduled_date: datetime
    expected_occupancy: int
    critical_resources: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self) -> None:
        """Validate clinical schedule data."""
        if not self.name or not self.name.strip():
            raise ValueError("Schedule name cannot be empty")
        if self.expected_occupancy < 0:
            raise ValueError("Expected occupancy cannot be negative")


@dataclass(frozen=True)
class ZoneReadinessSnapshot:
    """Immutable point-in-time readiness assessment - snapshot event.
    
    Snapshots are computed periodically and capture the zone readiness state.
    They are immutable records of system state at specific points in time.
    
    Attributes:
        snapshot_id: Unique snapshot identifier
        zone_id: Which zone was assessed
        machine_score: Machine readiness score (0-100)
        staff_score: Staff availability score (0-100)
        occupancy_score: Occupancy appropriateness score (0-100)
        risk_level: Overall risk assessment (LOW, MEDIUM, HIGH, CRITICAL)
        readiness_level: Readiness state (GREEN, YELLOW, RED)
        created_at: When snapshot was taken (UTC)
        metadata: Additional structured data (JSON-serializable dict)
    """
    snapshot_id: UUID
    zone_id: UUID
    machine_score: float
    staff_score: float
    occupancy_score: float
    risk_level: RiskLevel
    readiness_level: ZoneReadinessLevel
    created_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self) -> None:
        """Validate snapshot scores."""
        for score, name in [(self.machine_score, "machine"), 
                            (self.staff_score, "staff"),
                            (self.occupancy_score, "occupancy")]:
            if not (0 <= score <= 100):
                raise ValueError(f"{name}_score must be 0-100, got {score}")


@dataclass(frozen=True)
class AIPrediction:
    """AI model prediction of zone readiness - immutable prediction.
    
    Predictions come from ML models trained on historical snapshots.
    Each prediction is immutable for audit trail.
    
    Attributes:
        prediction_id: Unique prediction identifier
        zone_id: Which zone was predicted
        snapshot_id: Snapshot this prediction is based on
        predicted_state: Predicted readiness level
        confidence: Confidence level enum (HIGH, MEDIUM, LOW)
        confidence_score: Exact confidence (0-1.0)
        model_version: Version of AI model used
        created_at: When prediction was made (UTC)
        metadata: Additional prediction data
    """
    prediction_id: UUID
    zone_id: UUID
    snapshot_id: UUID
    predicted_state: ZoneReadinessLevel
    confidence: PredictionConfidenceLevel
    confidence_score: float
    model_version: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self) -> None:
        """Validate prediction confidence."""
        if not (0 <= self.confidence_score <= 1.0):
            raise ValueError(f"confidence_score must be 0-1.0, got {self.confidence_score}")


@dataclass(frozen=True)
class ActionRecommendation:
    """Recommended action based on readiness assessment - immutable.
    
    Recommendations are generated from snapshots and predictions.
    Immutable to preserve the reasoning for each recommendation.
    
    Attributes:
        recommendation_id: Unique recommendation identifier
        zone_id: Zone this action applies to
        action_type: Type of action (ALERT, ADJUST, ESCALATE, etc.)
        requires_approval: Whether human approval is needed
        severity: Severity/risk level (LOW, MEDIUM, HIGH, CRITICAL)
        description: Human-readable description of recommended action
        triggered_by_prediction: Optional prediction ID that triggered this
        created_at: When recommendation was generated (UTC)
    """
    recommendation_id: UUID
    zone_id: UUID
    action_type: ActionType
    requires_approval: bool
    severity: RiskLevel
    description: str
    triggered_by_prediction: Optional[UUID] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self) -> None:
        """Validate recommendation data."""
        if not self.description or not self.description.strip():
            raise ValueError("Recommendation description cannot be empty")


@dataclass(frozen=True)
class ActionApproval:
    """Human approval of a recommended action - immutable approval.
    
    Approvals are immutable records of human decision-making.
    
    Attributes:
        approval_id: Unique approval identifier
        recommendation_id: Which recommendation was approved/rejected
        human_id: Who made the approval
        status: APPROVED or REJECTED
        approval_time: When approval was recorded (UTC, may be None if pending)
        notes: Human's notes on approval
        created_at: When record was created (UTC)
    """
    approval_id: UUID
    recommendation_id: UUID
    human_id: UUID
    status: ActionApprovalStatus
    approval_time: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class ActionExecutionLog:
    """Immutable record of action execution - audit trail entry.
    
    These are immutable records for complete audit trail.
    One of: auto-executed (approval_id=None) or human-approved (approval_id set).
    
    Attributes:
        execution_id: Unique execution record identifier
        recommendation_id: Which action was executed
        approval_id: Approval record (None if auto-executed)
        status: Execution status (EXECUTED, PENDING, FAILED)
        executed_at: When execution started (UTC)
        completed_at: When execution finished (UTC)
        result_details: Execution outcome data (JSON-serializable dict)
        created_at: When record was created (UTC)
    """
    execution_id: UUID
    recommendation_id: UUID
    approval_id: Optional[UUID] = None
    status: ActionExecutionStatus = ActionExecutionStatus.PENDING
    executed_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result_details: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
