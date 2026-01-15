# ZRAOS Backend: Developer Reference Guide

Quick reference for developers working with the improved ZRAOS backend system.

---

## Configuration Usage

### Loading Configuration

```python
from config import config

# All configuration is validated on import
# Access specific configs:
config.database.host
config.database.port
config.api.port
config.ai_model.confidence_threshold
config.snapshot.compute_interval_seconds
config.recommendation.risk_threshold_critical

# Connection string for database
db_conn = config.database.connection_string
# Output: "postgresql://user:***@localhost:5432/zraos_db?sslmode=prefer"
# (Note: password is masked for logging)
```

### Environment Variables

```bash
# Database Configuration
export DB_HOST=localhost
export DB_PORT=5432
export DB_USER=zraos_user
export DB_PASSWORD=changeme
export DB_NAME=zraos_db
export DB_POOL_SIZE=10
export DB_MAX_OVERFLOW=20
export DB_ECHO=false
export DB_SSL_MODE=prefer

# API Configuration
export API_HOST=0.0.0.0
export API_PORT=8000
export API_DEBUG=false
export API_WORKERS=4
export API_REQUEST_TIMEOUT=30

# AI Model Configuration
export AI_MODEL_VERSION=v1.0
export AI_LOOKAHEAD_HOURS=4
export AI_CONFIDENCE_THRESHOLD=0.7
export AI_MAX_HISTORY_SNAPSHOTS=100

# Snapshot Configuration
export SNAPSHOT_INTERVAL_SECONDS=300
export SNAPSHOT_RETENTION_DAYS=30

# Recommendation Configuration
export RISK_THRESHOLD_CRITICAL=0.85
export RISK_THRESHOLD_HIGH=0.65
export RISK_THRESHOLD_MEDIUM=0.45
```

---

## API Endpoint Reference

### Module A: Occupancy Intelligence

**Log Occupancy Event**

```bash
POST /occupancy-events
Content-Type: application/json

{
  "occupant_id": "550e8400-e29b-41d4-a716-446655440000",
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "event_type": "ENTRY",
  "source": "RFID",
  "event_time": "2026-01-15T10:22:00Z"
}

Response: 201 Created
{
  "success": true,
  "event_id": "770e8400-e29b-41d4-a716-446655440002",
  "timestamp": "2026-01-15T10:22:00Z",
  "occupant_id": "550e8400-e29b-41d4-a716-446655440000",
  "zone_id": "660e8400-e29b-41d4-a716-446655440001"
}
```

**Get Occupancy History**

```bash
GET /zones/660e8400-e29b-41d4-a716-446655440001/occupancy-history?hours=24

Response: 200 OK
{
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "time_window_hours": 24,
  "event_count": 42,
  "events": [
    {
      "event_id": "...",
      "occupant_id": "...",
      "event_type": "ENTRY",
      "source": "RFID",
      "created_at": "2026-01-15T10:22:00Z"
    },
    ...
  ]
}
```

**Get Current Occupancy**

```bash
GET /zones/660e8400-e29b-41d4-a716-446655440001/current-occupancy

Response: 200 OK
{
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "current_occupancy": 5,
  "unexpected_presence": false,
  "timestamp": "2026-01-15T10:22:00Z"
}
```

### Module B: Machine Readiness

**Log Machine State Event**

```bash
POST /machine-events
Content-Type: application/json

{
  "machine_id": "880e8400-e29b-41d4-a716-446655440003",
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "new_state": "READY"
}

Response: 201 Created
{
  "success": true,
  "event_id": "990e8400-e29b-41d4-a716-446655440004",
  "timestamp": "2026-01-15T10:22:00Z",
  "machine_id": "880e8400-e29b-41d4-a716-446655440003",
  "new_state": "READY"
}
```

**Get Zone Machines**

```bash
GET /zones/660e8400-e29b-41d4-a716-446655440001/machines

Response: 200 OK
{
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "machine_count": 3,
  "machines": [
    {
      "machine_id": "...",
      "zone_id": "...",
      "current_state": "READY",
      "last_state_change": "2026-01-15T09:00:00Z"
    },
    ...
  ]
}
```

### Module C: Human Availability

**Log Human State Event**

```bash
POST /human-state-events
Content-Type: application/json

{
  "human_id": "aa0e8400-e29b-41d4-a716-446655440005",
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "new_state": "ON_DUTY"
}

Response: 201 Created
{
  "success": true,
  "event_id": "bb0e8400-e29b-41d4-a716-446655440006",
  "timestamp": "2026-01-15T10:22:00Z",
  "human_id": "aa0e8400-e29b-41d4-a716-446655440005",
  "new_state": "ON_DUTY"
}
```

**Get Zone Staff**

```bash
GET /zones/660e8400-e29b-41d4-a716-446655440001/staff

Response: 200 OK
{
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "staff_count": 8,
  "coverage_ratio": 0.8,
  "coverage_percentage": "80.0%",
  "staff": [
    {
      "human_id": "...",
      "current_availability_state": "ON_DUTY",
      "last_availability_change": "2026-01-15T08:00:00Z"
    },
    ...
  ]
}
```

### Module D: Planning & Intent

**Create Appointment**

```bash
POST /appointments
Content-Type: application/json

{
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "occupant_id": "550e8400-e29b-41d4-a716-446655440000",
  "appointment_type": "SURGERY",
  "scheduled_start": "2026-01-20T09:00:00Z",
  "scheduled_end": "2026-01-20T11:00:00Z"
}

Response: 201 Created
{
  "success": true,
  "appointment_id": "cc0e8400-e29b-41d4-a716-446655440007",
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "scheduled_start": "2026-01-20T09:00:00Z",
  "scheduled_end": "2026-01-20T11:00:00Z",
  "status": "scheduled"
}
```

### Module E: Zone Readiness Snapshot

**Compute Snapshot**

```bash
POST /zones/660e8400-e29b-41d4-a716-446655440001/snapshot

Response: 201 Created
{
  "success": true,
  "snapshot_id": "dd0e8400-e29b-41d4-a716-446655440008",
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "readiness_level": "GREEN",
  "risk_level": "LOW",
  "scores": {
    "machine": 92.5,
    "staff": 88.0,
    "occupancy": 85.5,
    "overall": 88.67
  },
  "timestamp": "2026-01-15T10:22:00Z"
}
```

**Get Zone Readiness**

```bash
GET /zones/660e8400-e29b-41d4-a716-446655440001/readiness

Response: 200 OK
{
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "readiness_level": "GREEN",
  "risk_level": "LOW",
  "scores": {
    "machine": 92.5,
    "staff": 88.0,
    "occupancy": 85.5
  },
  "current_occupancy": 5,
  "snapshot_timestamp": "2026-01-15T10:22:00Z",
  "prediction": {
    "predicted_state": "GREEN",
    "confidence": 0.92,
    "model_version": "v1.0"
  }
}
```

### Module F: AI Prediction

**Generate Prediction**

```bash
POST /zones/660e8400-e29b-41d4-a716-446655440001/predict?lookahead_hours=4

Response: 201 Created
{
  "success": true,
  "prediction_id": "ee0e8400-e29b-41d4-a716-446655440009",
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "predicted_state": "GREEN",
  "confidence": 0.87,
  "confidence_level": "HIGH",
  "lookahead_hours": 4,
  "model_version": "v1.0",
  "timestamp": "2026-01-15T10:22:00Z"
}
```

### Module G: Action Recommendations

**Generate Recommendations**

```bash
POST /zones/660e8400-e29b-41d4-a716-446655440001/recommendations

Response: 201 Created
{
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "recommendation_count": 2,
  "recommendations": [
    {
      "recommendation_id": "ff0e8400-e29b-41d4-a716-446655440010",
      "action_type": "ALERT",
      "risk_level": "MEDIUM",
      "description": "Monitor occupancy levels closely",
      "timestamp": "2026-01-15T10:22:00Z"
    },
    ...
  ],
  "timestamp": "2026-01-15T10:22:00Z"
}
```

### Module H: Action Approval

**Approve/Reject Action**

```bash
POST /actions/approve
Content-Type: application/json

{
  "recommendation_id": "ff0e8400-e29b-41d4-a716-446655440010",
  "human_id": "aa0e8400-e29b-41d4-a716-446655440005",
  "approve": true,
  "notes": "Approved by Dr. Smith"
}

Response: 201 Created
{
  "success": true,
  "approval_id": "1a0e8400-e29b-41d4-a716-446655440011",
  "recommendation_id": "ff0e8400-e29b-41d4-a716-446655440010",
  "status": "APPROVED",
  "approved_by": "aa0e8400-e29b-41d4-a716-446655440005",
  "approval_time": "2026-01-15T10:22:00Z",
  "notes": "Approved by Dr. Smith"
}
```

### Module I: Action Execution & Audit

**Execute Action**

```bash
POST /actions/execute?recommendation_id=ff0e8400-e29b-41d4-a716-446655440010&approval_id=1a0e8400-e29b-41d4-a716-446655440011

Response: 200 OK
{
  "success": true,
  "execution_id": "2b0e8400-e29b-41d4-a716-446655440012",
  "recommendation_id": "ff0e8400-e29b-41d4-a716-446655440010",
  "status": "executed",
  "timestamp": "2026-01-15T10:22:00Z",
  "details": "Action has been recorded in immutable audit trail"
}
```

**Get Execution History**

```bash
GET /zones/660e8400-e29b-41d4-a716-446655440001/execution-history?limit=10

Response: 200 OK
{
  "zone_id": "660e8400-e29b-41d4-a716-446655440001",
  "execution_count": 5,
  "limit": 10,
  "executions": [
    {
      "execution_id": "2b0e8400-e29b-41d4-a716-446655440012",
      "status": "executed",
      "timestamp": "2026-01-15T10:22:00Z"
    },
    ...
  ],
  "retrieved_at": "2026-01-15T10:23:00Z"
}
```

### Health Check

**System Health**

```bash
GET /health

Response: 200 OK
{
  "status": "healthy",
  "timestamp": "2026-01-15T10:22:00Z",
  "version": "1.0.0",
  "message": "ZRAOS API is operational"
}
```

---

## Error Handling

### HTTP Status Codes

- **201** - Resource created successfully
- **200** - Operation successful
- **400** - Validation error (bad request)
- **404** - Resource not found
- **422** - Unprocessable entity (invalid UUID, etc.)
- **500** - Server error
- **503** - Service unavailable

### Error Response Format

```json
{
  "detail": "Error message describing what went wrong"
}
```

### Common Errors

**Invalid UUID**

```bash
$ curl -X GET http://localhost:8000/zones/invalid/readiness
{"detail": "value is not a valid uuid"}
```

**Missing Required Field**

```bash
$ curl -X POST http://localhost:8000/occupancy-events \
  -H "Content-Type: application/json" \
  -d '{"zone_id": "660e8400-e29b-41d4-a716-446655440001"}'
{"detail": [{"loc": ["body", "occupant_id"], "msg": "field required", ...}]}
```

**Resource Not Found**

```bash
$ curl -X GET http://localhost:8000/zones/00000000-0000-0000-0000-000000000000/readiness
{"detail": "No snapshot found for zone"}
```

**Server Error**

```bash
$ curl -X POST http://localhost:8000/occupancy-events ...
{"detail": "Failed to log occupancy event"}
```

---

## Domain Models Reference

### Core Models

**Zone**

```python
Zone(
    zone_id: UUID,
    name: str,
    parent_zone_id: Optional[UUID] = None,
    path: str = "",
    created_at: datetime = now(),
    updated_at: datetime = now(),
    is_active: bool = True
)
```

**ZoneReadinessSnapshot**

```python
ZoneReadinessSnapshot(
    snapshot_id: UUID,
    zone_id: UUID,
    machine_score: float,  # 0-100
    staff_score: float,    # 0-100
    occupancy_score: float,  # 0-100
    risk_level: RiskLevel,  # LOW, MEDIUM, HIGH, CRITICAL
    readiness_level: ZoneReadinessLevel,  # GREEN, YELLOW, RED
    created_at: datetime = now(),
    metadata: Dict[str, Any] = {}
)
```

**AIPrediction**

```python
AIPrediction(
    prediction_id: UUID,
    zone_id: UUID,
    snapshot_id: UUID,
    predicted_state: ZoneReadinessLevel,  # GREEN, YELLOW, RED
    confidence: PredictionConfidenceLevel,  # HIGH, MEDIUM, LOW
    confidence_score: float,  # 0-1.0
    model_version: str,
    created_at: datetime = now(),
    metadata: Dict[str, Any] = {}
)
```

**ActionRecommendation**

```python
ActionRecommendation(
    recommendation_id: UUID,
    zone_id: UUID,
    action_type: ActionType,  # ALERT, ADJUST, ESCALATE, etc.
    requires_approval: bool,
    severity: RiskLevel,  # LOW, MEDIUM, HIGH, CRITICAL
    description: str,
    triggered_by_prediction: Optional[UUID] = None,
    created_at: datetime = now()
)
```

---

## Logging

### Log Levels

All operations are logged:

- **DEBUG** - Health checks and detailed internal operations
- **INFO** - Operation start, success with result IDs
- **WARNING** - Validation errors and type conversion failures
- **ERROR** - Unexpected exceptions (includes traceback)
- **CRITICAL** - Fatal configuration errors

### Example Logs

```
INFO: Logging occupancy event: 550e8400-e29b-41d4-a716-446655440000 → 660e8400-e29b-41d4-a716-446655440001
INFO: Occupancy event created: 770e8400-e29b-41d4-a716-446655440002
INFO: Fetching occupancy history: zone=660e8400-e29b-41d4-a716-446655440001, hours=24
INFO: No occupancy events found for zone 660e8400-e29b-41d4-a716-446655440001
WARNING: Validation error in occupancy event: occupant_id cannot be None
ERROR: Error logging occupancy event: ..., exc_info=True
```

---

## Development Patterns

### Creating a Domain Model

```python
from uuid import uuid4
from core.models import Zone
from core.enums import ZoneReadinessLevel, RiskLevel

# Create instance (validates in __post_init__)
zone = Zone(
    zone_id=uuid4(),
    name="ICU-1",
    parent_zone_id=uuid4(),
    path="Hospital/Floor-2/ICU-1",
    is_active=True
)

# Models are immutable (frozen=True)
zone.name = "ICU-2"  # FrozenInstanceError!
```

### Handling API Errors

```python
@router.post("/endpoint", status_code=201)
def my_endpoint(request: MyRequest) -> dict:
    """Docstring with purpose, params, returns, raises."""
    try:
        service, _, _, _, _, _, _, _, _ = _get_services()
        logger.info(f"Operation start: {request.id}")

        result = service.do_something(...)

        logger.info(f"Operation success: {result.id}")
        return {
            "success": True,
            "result_id": str(result.id),
            "timestamp": datetime.utcnow().isoformat()
        }
    except ValueError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid: {str(e)}")
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Operation failed")
```

---

## Useful Commands

### Test Configuration

```bash
python -c "from config import config; print(config.database.connection_string)"
```

### Run Server

```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

### Call API

```bash
curl -X GET http://localhost:8000/health
```

### Check Logs

```bash
# In production, configure logging output to files
# See utils/logger.py for configuration
```

---

## References

- **Configuration**: `config.py`
- **API Routes**: `api/routes.py`
- **Domain Models**: `core/models.py`
- **Enumerations**: `core/enums.py`
- **Repository Layer**: `database/repository.py`
- **Services**: `services/*.py`
- **Logging Setup**: `utils/logger.py`

---

## Support

For questions or issues:

1. Check the comprehensive docstrings in the code
2. Review the detailed improvement logs
3. Check error messages (they are now very descriptive)
4. Enable logging to trace execution flow

---

**Last Updated**: January 2026  
**Status**: ✅ Production Ready
