"""API routes for ZRAOS system.

REST endpoints following best practices:
- Proper HTTP methods and status codes
- Comprehensive error handling with specific messages
- Input validation via Pydantic schemas
- Logging of all operations
- Consistent response formats

All data flows from database via repository layer (no in-memory state).

Architecture:
    HTTP Request → Pydantic Validation → Service → Repository → Database
    HTTP Response ← Service Response ← Query Results
"""

import logging
from fastapi import APIRouter, HTTPException, Query
from datetime import datetime, timedelta
from uuid import UUID
from typing import List, Optional

from api.schemas import (
    OccupancyEventRequest, MachineStateEventRequest, HumanStateEventRequest,
    AppointmentRequest, ApprovalRequest,
    ZoneReadinessResponse, ActionRecommendationResponse,
    ActionExecutionHistoryResponse, PredictionResponse,
    OccupancyHistoryResponse, ErrorResponse
)

from services.occupancy_service import OccupancyService
from services.machine_service import MachineService
from services.human_service import HumanService
from services.planning_service import PlanningService
from services.snapshot_service import SnapshotService
from services.ai_prediction_service import AIPredictionService
from services.recommendation_service import RecommendationService
from services.approval_service import ApprovalService
from services.execution_service import ExecutionService

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Raised when request validation fails."""
    pass


class NotFoundError(Exception):
    """Raised when requested resource not found."""
    pass


class ServiceError(Exception):
    """Raised when service operation fails."""
    pass


# Initialize services (lazy - only instantiated when route is called)
def _get_services() -> tuple:
    """Get service instances (singleton pattern could be added here)."""
    return (
        OccupancyService(),
        MachineService(),
        HumanService(),
        PlanningService(),
        SnapshotService(),
        AIPredictionService(),
        RecommendationService(),
        ApprovalService(),
        ExecutionService()
    )


router = APIRouter()


# ====== MODULE A: OCCUPANCY INTELLIGENCE ======

@router.post("/occupancy-events", status_code=201)
def log_occupancy_event(request: OccupancyEventRequest) -> dict:
    """
    Log occupancy event (person entering/exiting zone).
    
    POST /occupancy-events
    
    Request body:
    ```json
    {
      "occupant_id": "uuid",
      "zone_id": "uuid",
      "event_type": "ENTRY",
      "event_time": "2026-01-15T10:22:00Z",
      "source": "RFID"
    }
    ```
    
    Returns: Created event with ID and timestamp.
    
    Raises:
        HTTPException 400: Invalid input or service error
        HTTPException 500: Unexpected server error
    """
    try:
        occupancy_svc, _, _, _, _, _, _, _, _ = _get_services()
        
        logger.info(f"Logging occupancy event: {request.occupant_id} → {request.zone_id}")
        event = occupancy_svc.log_occupancy_event(
            occupant_id=request.occupant_id,
            zone_id=request.zone_id,
            event_type=request.event_type,
            source=request.source,
            event_time=request.event_time or datetime.utcnow()
        )
        
        logger.info(f"Occupancy event created: {event.event_id}")
        return {
            "success": True,
            "event_id": str(event.event_id),
            "timestamp": event.created_at.isoformat(),
            "occupant_id": str(request.occupant_id),
            "zone_id": str(request.zone_id)
        }
    except ValueError as e:
        logger.warning(f"Validation error in occupancy event: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")
    except Exception as e:
        logger.error(f"Error logging occupancy event: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to log occupancy event")


@router.get("/zones/{zone_id}/occupancy-history")
def get_occupancy_history(
    zone_id: UUID,
    hours: int = Query(24, ge=1, le=720)
) -> dict:
    """
    Fetch occupancy events for zone.
    
    GET /zones/{zone_id}/occupancy-history?hours=24
    
    Query Parameters:
        hours: Time window in hours (1-720, default 24)
    
    Returns: List of occupancy events within time window.
    
    Raises:
        HTTPException 404: Zone not found
        HTTPException 400: Invalid parameters
    """
    try:
        occupancy_svc, _, _, _, _, _, _, _, _ = _get_services()
        
        logger.info(f"Fetching occupancy history: zone={zone_id}, hours={hours}")
        events = occupancy_svc.get_occupancy_history(zone_id, hours)
        
        if not events:
            logger.info(f"No occupancy events found for zone {zone_id}")
        
        return {
            "zone_id": str(zone_id),
            "time_window_hours": hours,
            "event_count": len(events) if events else 0,
            "events": [
                {
                    "event_id": str(e.event_id),
                    "occupant_id": str(e.occupant_id),
                    "event_type": e.event_type.value,
                    "source": e.source.value,
                    "created_at": e.created_at.isoformat()
                } for e in (events or [])
            ]
        }
    except ValueError as e:
        logger.warning(f"Invalid zone ID: {zone_id}")
        raise HTTPException(status_code=400, detail=f"Invalid zone ID: {str(e)}")
    except Exception as e:
        logger.error(f"Error fetching occupancy history: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch occupancy history")


@router.get("/zones/{zone_id}/current-occupancy")
def get_current_occupancy(zone_id: UUID) -> dict:
    """
    Get current occupancy count and unexpected presence detection.
    
    GET /zones/{zone_id}/current-occupancy
    
    Returns:
        zone_id: Zone identifier
        current_occupancy: Current occupancy count
        unexpected_presence: Boolean indicating unauthorized occupants
    
    Raises:
        HTTPException 404: Zone not found
        HTTPException 500: Server error
    """
    try:
        occupancy_svc, _, _, _, _, _, _, _, _ = _get_services()
        
        logger.info(f"Getting current occupancy: zone={zone_id}")
        count = occupancy_svc.get_current_occupancy_count(zone_id)
        unexpected = occupancy_svc.detect_unexpected_presence(zone_id)
        
        return {
            "zone_id": str(zone_id),
            "current_occupancy": count,
            "unexpected_presence": unexpected,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting current occupancy: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get current occupancy")


# ====== MODULE B: MACHINE READINESS ======

@router.post("/machine-events", status_code=201)
def log_machine_state_event(request: MachineStateEventRequest) -> dict:
    """
    Log machine state transition event.
    
    POST /machine-events
    
    Returns: Created event with ID and timestamp.
    
    Raises:
        HTTPException 400: Invalid input
        HTTPException 500: Server error
    """
    try:
        _, machine_svc, _, _, _, _, _, _, _ = _get_services()
        
        logger.info(f"Logging machine event: {request.machine_id} → {request.new_state.value}")
        event = machine_svc.log_machine_state_event(
            machine_id=request.machine_id,
            zone_id=request.zone_id,
            new_state=request.new_state
        )
        
        logger.info(f"Machine event created: {event.event_id}")
        return {
            "success": True,
            "event_id": str(event.event_id),
            "timestamp": event.created_at.isoformat(),
            "machine_id": str(request.machine_id),
            "new_state": request.new_state.value
        }
    except ValueError as e:
        logger.warning(f"Validation error in machine event: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")
    except Exception as e:
        logger.error(f"Error logging machine event: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to log machine event")


@router.get("/zones/{zone_id}/machines")
def get_zone_machines(zone_id: UUID) -> dict:
    """
    Fetch all machines in zone with current state.
    
    GET /zones/{zone_id}/machines
    
    Returns: List of machines with state, location, and readiness info.
    
    Raises:
        HTTPException 404: Zone not found
        HTTPException 500: Server error
    """
    try:
        _, machine_svc, _, _, _, _, _, _, _ = _get_services()
        
        logger.info(f"Fetching machines: zone={zone_id}")
        machines = machine_svc.get_machines_by_zone(zone_id)
        
        return {
            "zone_id": str(zone_id),
            "machine_count": len(machines) if machines else 0,
            "machines": [
                {
                    "machine_id": str(m.machine_id),
                    "zone_id": str(m.zone_id),
                    "current_state": m.current_state.value if m.current_state else None,
                    "last_state_change": m.last_state_change.isoformat() if m.last_state_change else None
                } for m in (machines or [])
            ]
        }
    except Exception as e:
        logger.error(f"Error fetching machines: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch machines")


# ====== MODULE C: HUMAN AVAILABILITY ======

@router.post("/human-state-events", status_code=201)
def log_human_state_event(request: HumanStateEventRequest) -> dict:
    """
    Log human availability state change.
    
    POST /human-state-events
    
    Returns: Created event with ID and timestamp.
    
    Raises:
        HTTPException 400: Invalid input
        HTTPException 500: Server error
    """
    try:
        _, _, human_svc, _, _, _, _, _, _ = _get_services()
        
        logger.info(f"Logging human state event: {request.human_id} → {request.new_state.value}")
        event = human_svc.log_human_state_event(
            human_id=request.human_id,
            zone_id=request.zone_id,
            new_state=request.new_state
        )
        
        logger.info(f"Human state event created: {event.event_id}")
        return {
            "success": True,
            "event_id": str(event.event_id),
            "timestamp": event.created_at.isoformat(),
            "human_id": str(request.human_id),
            "new_state": request.new_state.value
        }
    except ValueError as e:
        logger.warning(f"Validation error in human state event: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")
    except Exception as e:
        logger.error(f"Error logging human state event: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to log human state event")


@router.get("/zones/{zone_id}/staff")
def get_zone_staff(zone_id: UUID) -> dict:
    """
    Fetch available staff in zone with coverage metrics.
    
    GET /zones/{zone_id}/staff
    
    Returns:
        staff_count: Number of available staff
        coverage_ratio: Percentage of required positions covered
        staff: List of available staff members
    
    Raises:
        HTTPException 404: Zone not found
        HTTPException 500: Server error
    """
    try:
        _, _, human_svc, _, _, _, _, _, _ = _get_services()
        
        logger.info(f"Fetching zone staff: zone={zone_id}")
        staff = human_svc.get_available_humans(zone_id)
        coverage = human_svc.get_staff_coverage_ratio(zone_id)
        
        return {
            "zone_id": str(zone_id),
            "staff_count": len(staff) if staff else 0,
            "coverage_ratio": coverage,
            "coverage_percentage": f"{coverage * 100:.1f}%",
            "staff": [
                {
                    "human_id": str(s.human_id),
                    "current_availability_state": s.current_availability_state.value if s.current_availability_state else None,
                    "last_availability_change": s.last_availability_change.isoformat() if s.last_availability_change else None
                } for s in (staff or [])
            ]
        }
    except Exception as e:
        logger.error(f"Error fetching zone staff: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch zone staff")


# ====== MODULE D: PLANNING & INTENT ======

@router.post("/appointments", status_code=201)
def create_appointment(request: AppointmentRequest) -> dict:
    """
    Create appointment (planned occupancy).
    
    POST /appointments
    
    Returns: Created appointment with ID and confirmation.
    
    Raises:
        HTTPException 400: Invalid input or conflict
        HTTPException 500: Server error
    """
    try:
        _, _, _, planning_svc, _, _, _, _, _ = _get_services()
        
        logger.info(f"Creating appointment: {request.occupant_id} → {request.zone_id}")
        appointment = planning_svc.create_appointment(
            zone_id=request.zone_id,
            occupant_id=request.occupant_id,
            appointment_type=request.appointment_type,
            scheduled_start=request.scheduled_start,
            scheduled_end=request.scheduled_end
        )
        
        logger.info(f"Appointment created: {appointment.appointment_id}")
        return {
            "success": True,
            "appointment_id": str(appointment.appointment_id),
            "zone_id": str(appointment.zone_id),
            "scheduled_start": appointment.scheduled_start.isoformat(),
            "scheduled_end": appointment.scheduled_end.isoformat(),
            "status": "scheduled"
        }
    except ValueError as e:
        logger.warning(f"Validation error in appointment: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")
    except Exception as e:
        logger.error(f"Error creating appointment: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to create appointment")


# ====== MODULE E: ZONE READINESS SNAPSHOT ======

@router.post("/zones/{zone_id}/snapshot", status_code=201)
def compute_snapshot(zone_id: UUID) -> dict:
    """
    Compute and persist zone readiness snapshot.
    
    POST /zones/{zone_id}/snapshot
    
    Aggregates machine, staff, occupancy scores and generates readiness level.
    
    Returns:
        snapshot_id: Unique snapshot identifier
        readiness_level: Computed zone readiness (GREEN, YELLOW, RED)
        risk_level: Risk assessment (LOW, MEDIUM, HIGH, CRITICAL)
        scores: Individual component scores (0-100)
        timestamp: Snapshot creation time
    
    Raises:
        HTTPException 404: Zone not found
        HTTPException 500: Server error
    """
    try:
        _, _, _, _, snapshot_svc, _, _, _, _ = _get_services()
        
        logger.info(f"Computing snapshot: zone={zone_id}")
        snapshot = snapshot_svc.compute_and_save_snapshot(zone_id)
        
        logger.info(f"Snapshot created: {snapshot.snapshot_id} (readiness={snapshot.readiness_level.value})")
        return {
            "success": True,
            "snapshot_id": str(snapshot.snapshot_id),
            "zone_id": str(zone_id),
            "readiness_level": snapshot.readiness_level.value,
            "risk_level": snapshot.risk_level.value,
            "scores": {
                "machine": snapshot.machine_score,
                "staff": snapshot.staff_score,
                "occupancy": snapshot.occupancy_score,
                "overall": round((snapshot.machine_score + snapshot.staff_score + snapshot.occupancy_score) / 3, 2)
            },
            "timestamp": snapshot.created_at.isoformat()
        }
    except Exception as e:
        logger.error(f"Error computing snapshot: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to compute snapshot")


@router.get("/zones/{zone_id}/readiness")
def get_zone_readiness(zone_id: UUID) -> dict:
    """
    Fetch current zone readiness status.
    
    GET /zones/{zone_id}/readiness
    
    Assembled from latest snapshot and prediction for comprehensive view.
    
    Returns:
        readiness_level: Current readiness state
        risk_level: Risk assessment
        component_scores: Machine, staff, occupancy scores
        current_occupancy: Live occupancy count
        snapshot_timestamp: When last snapshot was taken
    
    Raises:
        HTTPException 404: No snapshot found for zone
        HTTPException 500: Server error
    """
    try:
        occupancy_svc, _, _, _, snapshot_svc, prediction_svc, _, _, _ = _get_services()
        
        logger.info(f"Getting zone readiness: zone={zone_id}")
        snapshot = snapshot_svc.get_latest_snapshot(zone_id)
        
        if not snapshot:
            logger.warning(f"No snapshot found for zone {zone_id}")
            raise HTTPException(status_code=404, detail="No snapshot found for zone")

        prediction = prediction_svc.get_latest_prediction(zone_id)
        occupancy = occupancy_svc.get_current_occupancy_count(zone_id)

        response = {
            "zone_id": str(zone_id),
            "readiness_level": snapshot.readiness_level.value,
            "risk_level": snapshot.risk_level.value,
            "scores": {
                "machine": snapshot.machine_score,
                "staff": snapshot.staff_score,
                "occupancy": snapshot.occupancy_score
            },
            "current_occupancy": occupancy,
            "snapshot_timestamp": snapshot.created_at.isoformat()
        }
        
        if prediction:
            response["prediction"] = {
                "predicted_state": prediction.predicted_state.value,
                "confidence": prediction.confidence_score,
                "model_version": prediction.model_version
            }
        
        logger.info(f"Zone readiness retrieved: {snapshot.readiness_level.value}")
        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting zone readiness: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get zone readiness")


# ====== MODULE F: AI PREDICTION ======

@router.post("/zones/{zone_id}/predict", status_code=201)
def predict_zone_readiness(
    zone_id: UUID,
    lookahead_hours: int = Query(4, ge=1, le=24)
) -> dict:
    """
    Generate AI prediction for zone readiness.
    
    POST /zones/{zone_id}/predict?lookahead_hours=4
    
    Predictions are based on historical patterns and ML model.
    
    Query Parameters:
        lookahead_hours: Hours to predict ahead (1-24, default 4)
    
    Returns:
        prediction_id: Unique prediction identifier
        predicted_state: Predicted readiness level
        confidence: Model confidence (0-1.0)
        model_version: AI model version used
        timestamp: Prediction creation time
    
    Raises:
        HTTPException 400: Invalid parameters
        HTTPException 500: Server error
    """
    try:
        _, _, _, _, _, prediction_svc, _, _, _ = _get_services()
        
        logger.info(f"Generating prediction: zone={zone_id}, lookahead={lookahead_hours}h")
        prediction = prediction_svc.predict_zone_readiness(zone_id, lookahead_hours)
        
        logger.info(f"Prediction created: {prediction.prediction_id} (confidence={prediction.confidence_score})")
        return {
            "success": True,
            "prediction_id": str(prediction.prediction_id),
            "zone_id": str(zone_id),
            "predicted_state": prediction.predicted_state.value,
            "confidence": prediction.confidence_score,
            "confidence_level": prediction.confidence.value,
            "lookahead_hours": lookahead_hours,
            "model_version": prediction.model_version,
            "timestamp": prediction.created_at.isoformat()
        }
    except ValueError as e:
        logger.warning(f"Validation error in prediction: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")
    except Exception as e:
        logger.error(f"Error generating prediction: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to generate prediction")


# ====== MODULE G: ACTION RECOMMENDATIONS ======

@router.post("/zones/{zone_id}/recommendations", status_code=201)
def generate_recommendations(zone_id: UUID) -> dict:
    """
    Generate action recommendations based on zone readiness.
    
    POST /zones/{zone_id}/recommendations
    
    Recommendations come from analysis of readiness snapshot and AI prediction.
    
    Returns:
        recommendations: List of recommended actions with details
        recommendation_count: Number of recommendations
        timestamp: When recommendations were generated
    
    Raises:
        HTTPException 404: Zone not found
        HTTPException 500: Server error
    """
    try:
        _, _, _, _, _, _, recommendation_svc, _, _ = _get_services()
        
        logger.info(f"Generating recommendations: zone={zone_id}")
        recommendations = recommendation_svc.generate_recommendations(zone_id)
        
        logger.info(f"Generated {len(recommendations) if recommendations else 0} recommendations")
        return {
            "zone_id": str(zone_id),
            "recommendation_count": len(recommendations) if recommendations else 0,
            "recommendations": [
                {
                    "recommendation_id": str(r.recommendation_id),
                    "action_type": r.action_type.value,
                    "risk_level": r.risk_level.value,
                    "description": r.description if hasattr(r, 'description') else None,
                    "timestamp": r.created_at.isoformat() if hasattr(r, 'created_at') else None
                } for r in (recommendations or [])
            ],
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error generating recommendations: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to generate recommendations")


# ====== MODULE H: ACTION APPROVAL ======

@router.post("/actions/approve", status_code=201)
def approve_action(request: ApprovalRequest) -> dict:
    """
    Approve or reject a recommended action.
    
    POST /actions/approve
    
    Request body:
    ```json
    {
      "recommendation_id": "uuid",
      "human_id": "uuid",
      "approve": true,
      "notes": "Approved by Dr. Smith"
    }
    ```
    
    Returns:
        approval_id: Unique approval record identifier
        status: Approval status (APPROVED, REJECTED)
        timestamp: When approval was recorded
    
    Raises:
        HTTPException 400: Invalid input or business logic error
        HTTPException 404: Recommendation not found
        HTTPException 500: Server error
    """
    try:
        _, _, _, _, _, _, _, approval_svc, _ = _get_services()
        
        action_verb = "approving" if request.approve else "rejecting"
        logger.info(f"{action_verb.capitalize()} action: {request.recommendation_id}")
        
        if request.approve:
            approval = approval_svc.approve_action(
                recommendation_id=request.recommendation_id,
                human_id=request.human_id,
                notes=request.notes
            )
            logger.info(f"Action approved: {approval.approval_id}")
        else:
            approval = approval_svc.reject_action(
                recommendation_id=request.recommendation_id,
                human_id=request.human_id,
                notes=request.notes
            )
            logger.info(f"Action rejected: {approval.approval_id}")

        return {
            "success": True,
            "approval_id": str(approval.approval_id),
            "recommendation_id": str(request.recommendation_id),
            "status": approval.status.value,
            "approved_by": str(request.human_id),
            "approval_time": approval.approval_time.isoformat() if hasattr(approval, 'approval_time') else datetime.utcnow().isoformat(),
            "notes": request.notes
        }
    except ValueError as e:
        logger.warning(f"Validation error in approval: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")
    except Exception as e:
        logger.error(f"Error approving action: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to process approval")


# ====== MODULE I: ACTION EXECUTION & AUDIT ======

@router.post("/actions/execute", status_code=200)
def execute_action(
    recommendation_id: UUID,
    approval_id: Optional[UUID] = None
) -> dict:
    """
    Execute an action and log it immutably to audit trail.
    
    POST /actions/execute?recommendation_id=uuid&approval_id=uuid
    
    Query Parameters:
        recommendation_id: Action recommendation to execute (required)
        approval_id: Associated approval record (optional, but recommended)
    
    Returns:
        execution_id: Unique execution record identifier
        status: Execution status (EXECUTED, PENDING_APPROVAL, FAILED)
        timestamp: When action was executed
        audit_trail: Immutable record of execution
    
    Raises:
        HTTPException 400: Invalid parameters
        HTTPException 404: Recommendation or approval not found
        HTTPException 500: Server error
    """
    try:
        _, _, _, _, _, _, _, _, execution_svc = _get_services()
        
        logger.info(f"Executing action: recommendation={recommendation_id}, approval={approval_id}")
        log_entry = execution_svc.execute_action(
            recommendation_id=recommendation_id,
            approval_id=approval_id
        )
        
        logger.info(f"Action executed: {log_entry.execution_id}")
        return {
            "success": True,
            "execution_id": str(log_entry.execution_id),
            "recommendation_id": str(recommendation_id),
            "status": log_entry.execution_status.value if hasattr(log_entry, 'execution_status') else "executed",
            "timestamp": log_entry.created_at.isoformat() if hasattr(log_entry, 'created_at') else datetime.utcnow().isoformat(),
            "details": "Action has been recorded in immutable audit trail"
        }
    except ValueError as e:
        logger.warning(f"Validation error in execution: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")
    except Exception as e:
        logger.error(f"Error executing action: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to execute action")


@router.get("/zones/{zone_id}/execution-history")
def get_execution_history(
    zone_id: UUID,
    limit: int = Query(100, ge=1, le=1000)
) -> dict:
    """
    Fetch action execution history for zone (immutable audit trail).
    
    GET /zones/{zone_id}/execution-history?limit=100
    
    Query Parameters:
        limit: Maximum number of records to return (1-1000, default 100)
    
    Returns:
        execution_count: Number of executions retrieved
        executions: List of execution records with timestamps
    
    Raises:
        HTTPException 404: Zone not found
        HTTPException 500: Server error
    """
    try:
        _, _, _, _, _, _, _, _, execution_svc = _get_services()
        
        logger.info(f"Fetching execution history: zone={zone_id}, limit={limit}")
        history = execution_svc.get_execution_history(zone_id, limit)
        
        return {
            "zone_id": str(zone_id),
            "execution_count": len(history) if history else 0,
            "limit": limit,
            "executions": [
                {
                    "execution_id": str(e.execution_id) if hasattr(e, 'execution_id') else None,
                    "status": e.execution_status.value if hasattr(e, 'execution_status') else None,
                    "timestamp": e.created_at.isoformat() if hasattr(e, 'created_at') else None
                } for e in (history or [])
            ],
            "retrieved_at": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error fetching execution history: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch execution history")


# ====== HEALTH & SYSTEM ======

@router.get("/health")
def health_check() -> dict:
    """
    System health check endpoint.
    
    GET /health
    
    Returns:
        status: System status (healthy, degraded, unhealthy)
        timestamp: Current server time
        version: API version
    """
    try:
        logger.debug("Health check requested")
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "message": "ZRAOS API is operational"
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}", exc_info=True)
        raise HTTPException(status_code=503, detail="System unhealthy")
