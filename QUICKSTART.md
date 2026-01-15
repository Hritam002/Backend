"""
QUICK START GUIDE - ZRAOS Backend

Get the system running in 5 minutes.
"""

# ==============================================================================

# STEP 1: INSTALL DEPENDENCIES

# ==============================================================================

"""
In terminal:

cd Backend
python -m venv venv

# On Windows:

venv\Scripts\activate

# On macOS/Linux:

source venv/bin/activate

pip install -r requirements.txt
"""

# ==============================================================================

# STEP 2: CONFIGURE ENVIRONMENT

# ==============================================================================

"""
Create .env file:

cp .env.example .env

Edit .env with your settings (minimum):

DB_HOST=localhost
DB_PORT=5432
DB_USER=zraos_user
DB_PASSWORD=your_password
DB_NAME=zraos_db
"""

# ==============================================================================

# STEP 3: SETUP DATABASE

# ==============================================================================

"""
Create PostgreSQL database (if not exists):

createdb -U postgres zraos_db

Then run your ERD schema DDL (when ready):

psql -U zraos_user -d zraos_db < schema.sql
"""

# ==============================================================================

# STEP 4: RUN THE APPLICATION

# ==============================================================================

"""
Start the server:

python app.py

Output will show:

INFO: Uvicorn running on http://0.0.0.0:8000

Then visit:

http://localhost:8000 → Root endpoint info
http://localhost:8000/docs → Interactive Swagger API docs
"""

# ==============================================================================

# STEP 5: TEST WITH EXAMPLE REQUESTS

# ==============================================================================

"""
Using curl or Postman:

1. Log an occupancy event (Module A):

   POST http://localhost:8000/occupancy-events
   Content-Type: application/json

   {
   "occupant_id": "550e8400-e29b-41d4-a716-446655440000",
   "zone_id": "550e8400-e29b-41d4-a716-446655440001",
   "event_type": "ENTRY",
   "source": "RFID",
   "event_time": "2026-01-15T10:22:00Z"
   }

2. Get current occupancy (Module A):

   GET http://localhost:8000/zones/550e8400-e29b-41d4-a716-446655440001/current-occupancy

3. Compute zone readiness snapshot (Module E):

   POST http://localhost:8000/zones/550e8400-e29b-41d4-a716-446655440001/snapshot

4. Get zone readiness status (Module E):

   GET http://localhost:8000/zones/550e8400-e29b-41d4-a716-446655440001/readiness

5. Generate AI prediction (Module F):

   POST http://localhost:8000/zones/550e8400-e29b-41d4-a716-446655440001/predict?lookahead_hours=4

6. Get action recommendations (Module G):
   POST http://localhost:8000/zones/550e8400-e29b-41d4-a716-446655440001/recommendations
   """

# ==============================================================================

# FILE STRUCTURE AT A GLANCE

# ==============================================================================

"""
Backend/
├── app.py ← START HERE: Main application
├── config.py ← Configuration from environment
├── requirements.txt ← Python dependencies
│
├── core/
│ ├── models.py ← Domain classes (Zones, Machines, etc.)
│ └── enums.py ← State enums (Ready/Degraded/Not_Ready, etc.)
│
├── database/
│ └── repository.py ← Data access layer (DB placeholders)
│
├── services/ ← Business logic (9 modules A-I)
│ ├── occupancy_service.py ← Module A: Occupancy
│ ├── machine_service.py ← Module B: Machines
│ ├── human_service.py ← Module C: Human resources
│ ├── planning_service.py ← Module D: Schedules/Appointments
│ ├── snapshot_service.py ← Module E: Readiness snapshots
│ ├── ai_prediction_service.py ← Module F: AI predictions
│ ├── recommendation_service.py ← Module G: Action recommendations
│ ├── approval_service.py ← Module H: Human approval workflow
│ └── execution_service.py ← Module I: Action execution & audit
│
├── api/
│ ├── routes.py ← REST API endpoints
│ └── schemas.py ← Request/response schemas
│
└── utils/
└── logger.py ← Logging utilities
"""

# ==============================================================================

# KEY CONCEPTS

# ==============================================================================

"""
ZONES
The unit of everything. All computations are zone-scoped.

Example: "Operating Room 1" = Zone
With machines, staff, schedules, occupancy

EVENTS
Immutable records of state changes.

Types: - OCCUPANCY_EVENTS (person enters/exits) - MACHINE_STATE_EVENTS (machine changes state) - HUMAN_STATE_EVENTS (staff availability changes)

SNAPSHOTS
Immutable point-in-time zone readiness assessment.

Contains: - machine_score (0-100) - staff_score (0-100) - occupancy_score (0-100) - risk_level (LOW / MEDIUM / HIGH / CRITICAL) - readiness_level (READY / DEGRADED / NOT_READY)

PREDICTIONS
AI evaluates snapshots and predicts future readiness.

AI NEVER executes actions. It only evaluates zones.

RECOMMENDATIONS
Actions suggested based on readiness assessment.

Types: - ENERGY_REDUCTION - MACHINE_STANDBY - STAFF_ALERT - ESCALATION_REQUIRED

APPROVALS
Human authorization for critical actions.

If recommendation.requires_approval = true:
Must be approved before execution.

EXECUTION LOG
Immutable audit trail of every action taken.

Records: - What was executed - When it was executed - By whom (if manual) or by system (if auto) - Result details
"""

# ==============================================================================

# TESTING THE DATA FLOW

# ==============================================================================

"""
To test the complete flow:

1. Create occupancy events:
   POST /occupancy-events (multiple times)

2. Compute snapshot:
   POST /zones/{zone_id}/snapshot

3. Get readiness:
   GET /zones/{zone_id}/readiness

4. Generate prediction:
   POST /zones/{zone_id}/predict

5. Generate recommendations:
   POST /zones/{zone_id}/recommendations

6. Approve action (if requires_approval=true):
   POST /actions/approve

7. Execute action:
   POST /actions/execute

8. Check audit trail:
   GET /zones/{zone_id}/execution-history
   """

# ==============================================================================

# DATABASE IMPLEMENTATION NEXT STEPS

# ==============================================================================

"""
The system is currently using placeholder queries. To make it functional:

1. Find all "# PLACEHOLDER" comments in database/repository.py

2. Replace with actual SQL:

   Example:

   BEFORE:
   def get_zone_by_id(self, zone_id: UUID) -> Optional[Zone]: # PLACEHOLDER: SELECT \* FROM zones WHERE zone_id = ?
   pass

   AFTER:
   def get_zone_by_id(self, zone_id: UUID) -> Optional[Zone]:
   query = "SELECT \* FROM zones WHERE zone_id = %s"
   result = db.execute(query, (zone_id,))
   if result:
   return Zone(\*\*result)
   return None

3. Test each query against your database

4. Use SQLAlchemy ORM or raw queries (choose one approach)
   """

# ==============================================================================

# TROUBLESHOOTING

# ==============================================================================

"""
Error: "No snapshot found for zone"
→ You haven't computed a snapshot yet
→ POST /zones/{zone_id}/snapshot first

Error: "Zone {zone_id} not found"
→ Zone doesn't exist in database
→ Create a zone via database insert first

Error: Database connection refused
→ Check DB_HOST, DB_PORT in .env
→ Ensure PostgreSQL is running
→ Check DB_USER and DB_PASSWORD credentials

Error: pydantic validation error
→ Check request JSON format matches schema
→ All UUIDs should be valid UUID format
→ Timestamps should be ISO 8601 format
"""

# ==============================================================================

# PRODUCTION DEPLOYMENT

# ==============================================================================

"""
To deploy to production:

1. Install production WSGI server:
   pip install gunicorn

2. Run with multiple workers:
   gunicorn -w 4 -b 0.0.0.0:8000 wsgi:app

3. Put nginx in front:

   - Handles SSL/TLS
   - Load balancing
   - Static files
   - Rate limiting

4. Setup environment variables:

   - Database credentials
   - AI model path
   - Risk thresholds
   - Logging configuration

5. Enable monitoring:
   - Application metrics (Prometheus)
   - Error tracking (Sentry)
   - Log aggregation (ELK)
     """

# ==============================================================================

# NEXT: READING THE CODE

# ==============================================================================

"""
Start with:

1. app.py
   → See how FastAPI is configured
   → Understand the lifespan hooks

2. config.py
   → See all configuration options
   → Understand how environment variables map

3. core/models.py
   → Understand domain model classes
   → See all attributes of each entity

4. services/snapshot_service.py
   → See how multiple modules are composed
   → Understand the rule engine logic

5. api/routes.py
   → See all API endpoints
   → Understand request/response patterns

6. database/repository.py
   → See data access patterns
   → Identify all # PLACEHOLDER queries to implement
   """
