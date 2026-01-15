"""Enumerations for ZRAOS system states and types."""

from enum import Enum


class OccupancyEventType(Enum):
    """Occupancy event types."""
    ENTRY = "ENTRY"
    EXIT = "EXIT"


class OccupancySource(Enum):
    """Sources for occupancy event data."""
    RFID = "RFID"
    MANUAL = "MANUAL"
    SENSOR = "SENSOR"
    APPOINTMENT_BASED = "APPOINTMENT_BASED"


class MachineState(Enum):
    """Machine operational states."""
    READY = "READY"
    STANDBY = "STANDBY"
    MAINTENANCE = "MAINTENANCE"
    FAILED = "FAILED"


class HumanAvailabilityState(Enum):
    """Human resource availability states."""
    ON_DUTY = "ON_DUTY"
    OFF_DUTY = "OFF_DUTY"
    ON_BREAK = "ON_BREAK"
    FATIGUE_WARNING = "FATIGUE_WARNING"


class ZoneReadinessLevel(Enum):
    """Zone readiness classification."""
    READY = "READY"
    DEGRADED = "DEGRADED"
    NOT_READY = "NOT_READY"


class RiskLevel(Enum):
    """Risk level classification."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ActionType(Enum):
    """Types of recommended actions."""
    ENERGY_REDUCTION = "ENERGY_REDUCTION"
    MACHINE_STANDBY = "MACHINE_STANDBY"
    STAFF_ALERT = "STAFF_ALERT"
    ESCALATION_REQUIRED = "ESCALATION_REQUIRED"


class ActionApprovalStatus(Enum):
    """Status of action approval."""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class ActionExecutionStatus(Enum):
    """Status of action execution."""
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    REVERTED = "REVERTED"


class AppointmentType(Enum):
    """Types of appointments/schedules."""
    SURGERY = "SURGERY"
    CONSULTATION = "CONSULTATION"
    MAINTENANCE = "MAINTENANCE"
    EMERGENCY = "EMERGENCY"


class PredictionConfidenceLevel(Enum):
    """Confidence levels for AI predictions."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
