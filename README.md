# ZRAOS Backend

ZRAOS = Zone Readiness & Action Orchestration System

A production-ready backend system for real-time zone readiness assessment and safe action orchestration.

## Architecture

```
Database (PostgreSQL with ERD)
         ↓
Repository Layer (database/repository.py)
         ↓
Service Layer (services/*.py)
  ├─ Module A: Occupancy Intelligence
  ├─ Module B: Machine Readiness Intelligence
  ├─ Module C: Human Availability Intelligence
  ├─ Module D: Planning & Intent Layer
  ├─ Module E: Zone Readiness Snapshot Engine
  ├─ Module F: AI Prediction Layer
  ├─ Module G: Action Recommendation Engine
  ├─ Module H: Human-in-the-Loop Approval
  └─ Module I: Action Execution & Audit
         ↓
API Layer (api/routes.py)
         ↓
FastAPI Application (app.py)
```

## File Structure

```
Backend/
├── app.py                      # FastAPI application entry point
├── config.py                   # Configuration management
├── requirements.txt            # Python dependencies
├── wsgi.py                     # Production WSGI entry point
│
├── core/                       # Domain models and enums
│   ├── __init__.py
│   ├── models.py              # Domain classes (Zone, Machine, Human, etc.)
│   └── enums.py               # State enums (MachineState, RiskLevel, etc.)
│
├── database/                   # Data access layer
│   ├── __init__.py
│   └── repository.py          # Repository classes with DB placeholders
│
├── services/                   # Business logic (Modules A-I)
│   ├── __init__.py
│   ├── occupancy_service.py       # Module A: Occupancy Intelligence
│   ├── machine_service.py         # Module B: Machine Readiness
│   ├── human_service.py           # Module C: Human Availability
│   ├── planning_service.py        # Module D: Planning & Intent
│   ├── snapshot_service.py        # Module E: Snapshot Engine
│   ├── ai_prediction_service.py   # Module F: AI Predictions
│   ├── recommendation_service.py  # Module G: Action Recommendations
│   ├── approval_service.py        # Module H: Human Approval
│   └── execution_service.py       # Module I: Execution & Audit
│
├── api/                        # REST API layer
│   ├── __init__.py
│   ├── routes.py              # API endpoints (all 9 modules)
│   └── schemas.py             # Request/response schemas (Pydantic)
│
└── utils/                      # Utilities
    ├── __init__.py
    └── logger.py              # Logging setup
```

## Key Design Principles

1. **Single Source of Truth**: All data from ERD tables via repositories
2. **Event Sourced**: Every state change is an immutable event
3. **Snapshot Assisted**: Readiness snapshots for fast inference
4. **AI Augmented**: Predictions inform recommendations, not execute actions
5. **Human-in-Loop**: Critical actions require approval
6. **Auditable**: Complete forensic trace of all actions
7. **Zone-Scoped**: All computations are zone-centric

## Data Flow

```
Occupancy Event ─┐
Machine Event    ├─> Snapshot Engine ─> AI Prediction
Human State Event┘                           │
                                             ↓
                                     Action Recommendation
                                             │
                                ┌────────Requires Approval────────┐
                                ↓                                   ↓
                        Action Approval                      Auto-Execution
                                ↓                                   ↓
                         Execution Log                     Execution Log
```

## Installation

### 1. Setup Python Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your database and settings
```

### 3. Database Setup

The repositories expect a PostgreSQL database initialized with the ERD schema.

```bash
# Placeholder: Run SQL DDL from your schema definition
psql -U zraos_user -d zraos_db -f schema.sql
```

## Running the Application

### Development

```bash
python app.py
```

The API will be available at `http://localhost:8000`

API documentation: `http://localhost:8000/docs`

### Production

```bash
gunicorn -w 4 -b 0.0.0.0:8000 wsgi:app
```

## API Endpoints

All endpoints follow REST conventions and are organized by module:

### Module A: Occupancy Intelligence

- `POST /occupancy-events` - Log occupancy event
- `GET /zones/{zone_id}/current-occupancy` - Get current count
- `GET /zones/{zone_id}/occupancy-history` - Fetch history

### Module B: Machine Readiness

- `POST /machine-events` - Log machine state change
- `GET /zones/{zone_id}/machines` - Get zone machines

### Module C: Human Availability

- `POST /human-state-events` - Log human state change
- `GET /zones/{zone_id}/staff` - Get available staff

### Module D: Planning

- `POST /appointments` - Create appointment

### Module E: Snapshot Engine

- `POST /zones/{zone_id}/snapshot` - Compute snapshot
- `GET /zones/{zone_id}/readiness` - Get readiness status

### Module F: AI Predictions

- `POST /zones/{zone_id}/predict` - Generate prediction

### Module G: Recommendations

- `POST /zones/{zone_id}/recommendations` - Generate recommendations

### Module H: Approval

- `POST /actions/approve` - Approve/reject action

### Module I: Execution

- `POST /actions/execute` - Execute action
- `GET /zones/{zone_id}/execution-history` - Get execution history

## Service Usage Example

```python
from services.occupancy_service import OccupancyService
from services.snapshot_service import SnapshotService
from core.enums import OccupancyEventType

# Log occupancy event
occupancy_svc = OccupancyService()
occupancy_svc.log_occupancy_event(
    occupant_id=uuid4(),
    zone_id=uuid4(),
    event_type=OccupancyEventType.ENTRY,
    source="RFID",
    event_time=datetime.utcnow()
)

# Compute readiness snapshot
snapshot_svc = SnapshotService()
snapshot = snapshot_svc.compute_and_save_snapshot(zone_id)

print(f"Readiness: {snapshot.readiness_level}")
print(f"Risk: {snapshot.risk_level}")
```

## Database Placeholders

All repository methods contain `# PLACEHOLDER` comments indicating where actual SQL queries should be implemented.

The repositories are designed to work with any SQL database, but expect:

- Tables matching the ERD schema
- UUID primary keys
- Timestamp fields (created_at, updated_at, etc.)

## Configuration

See `config.py` for all configuration options. All can be overridden via environment variables.

## Testing

(To be implemented - unit tests for services, integration tests for API)

## Next Steps

1. Implement SQL DDL from ERD
2. Replace repository placeholders with actual SQL queries
3. Implement AI model (Module F)
4. Add comprehensive test suite
5. Setup database migrations (Alembic)
6. Add authentication/authorization
7. Add request validation and error handling
8. Deploy to production environment

---

**Golden Rule**: If it's not in the ER diagram, it does not exist in this system.
