"""API request and response schemas (Pydantic)."""

from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from core.enums import (
    OccupancyEventType, MachineState, HumanAvailabilityState,
    ZoneReadinessLevel, RiskLevel, ActionType, ActionApprovalStatus
)


# ====== REQUEST SCHEMAS ======

class OccupancyEventRequest(BaseModel):
    """Request: Log occupancy event."""
    occupant_id: UUID
    zone_id: UUID
    event_type: OccupancyEventType
    source: str
    event_time: Optional[datetime] = None


class MachineStateEventRequest(BaseModel):
    """Request: Log machine state transition."""
    machine_id: UUID
    zone_id: UUID
    new_state: MachineState


class HumanStateEventRequest(BaseModel):
    """Request: Log human availability change."""
    human_id: UUID
    zone_id: UUID
    new_state: HumanAvailabilityState


class AppointmentRequest(BaseModel):
    """Request: Create appointment."""
    zone_id: UUID
    occupant_id: Optional[UUID]
    appointment_type: str
    scheduled_start: datetime
    scheduled_end: datetime


class ApprovalRequest(BaseModel):
    """Request: Approve or reject action."""
    recommendation_id: UUID
    human_id: UUID
    approve: bool
    notes: Optional[str] = None


# ====== RESPONSE SCHEMAS ======

class ZoneReadinessResponse(BaseModel):
    """Response: Current zone readiness status."""
    zone_id: UUID
    readiness_level: ZoneReadinessLevel
    risk_level: RiskLevel
    machine_score: float
    staff_score: float
    occupancy_score: float
    current_occupancy: int
    snapshot_timestamp: datetime

    class Config:
        from_attributes = True


class ActionRecommendationResponse(BaseModel):
    """Response: Recommended action."""
    recommendation_id: UUID
    zone_id: UUID
    action_type: ActionType
    requires_approval: bool
    severity: RiskLevel
    description: str
    created_at: datetime

    class Config:
        from_attributes = True


class ActionExecutionHistoryResponse(BaseModel):
    """Response: Action execution record."""
    execution_id: UUID
    recommendation_id: UUID
    status: str
    executed_at: Optional[datetime]
    completed_at: Optional[datetime]
    result_details: Dict[str, Any]

    class Config:
        from_attributes = True


class PredictionResponse(BaseModel):
    """Response: AI prediction."""
    prediction_id: UUID
    zone_id: UUID
    predicted_state: ZoneReadinessLevel
    confidence: str
    confidence_score: float
    model_version: str
    created_at: datetime

    class Config:
        from_attributes = True


class OccupancyHistoryResponse(BaseModel):
    """Response: Occupancy events."""
    event_id: UUID
    occupant_id: UUID
    event_type: OccupancyEventType
    event_time: datetime

    class Config:
        from_attributes = True


class ErrorResponse(BaseModel):
    """Response: Error message."""
    error: str
    detail: Optional[str] = None
