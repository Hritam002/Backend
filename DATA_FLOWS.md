"""
COMPLETE DATA FLOW DIAGRAMS & EXAMPLES

Visual representation of how data flows through ZRAOS.
"""

# ==============================================================================

# FLOW 1: OCCUPANCY EVENT INGESTION (Module A)

# ==============================================================================

"""
┌─────────────────────────────────────────────────────────────────────┐
│ OCCUPANCY EVENT INGESTION FLOW │
└─────────────────────────────────────────────────────────────────────┘

1. PHYSICAL WORLD
   ↓
   Person walks into Zone "OR1" (RFID detected)

2. API REQUEST
   ↓
   POST /occupancy-events
   {
   "occupant_id": "uuid-doctor-123",
   "zone_id": "uuid-or1",
   "event_type": "ENTRY",
   "source": "RFID",
   "event_time": "2026-01-15T10:22:00Z"
   }

3. ROUTE HANDLER (api/routes.py)
   ↓
   log_occupancy_event()

4. SERVICE LAYER (services/occupancy_service.py)
   ↓
   occupancy_svc.log_occupancy_event(
   occupant_id, zone_id, ENTRY, "RFID", time
   )

5. REPOSITORY LAYER (database/repository.py)
   ↓
   occupancy_repo.log_occupancy_event(OccupancyEvent)

   # PLACEHOLDER: INSERT INTO occupancy_events (

   # event_id, occupant_id, zone_id, event_type,

   # event_time, source, created_at

   # ) VALUES (...)

6. DATABASE
   ↓
   occupancy_events table

   | event_id | occupant_id     | zone_id  | event_type | event_time       | source |
   | -------- | --------------- | -------- | ---------- | ---------------- | ------ |
   | uuid-1   | uuid-doctor-123 | uuid-or1 | ENTRY      | 2026-01-15 10:22 | RFID   |

7. API RESPONSE
   ↓
   {
   "success": true,
   "event_id": "uuid-1",
   "timestamp": "2026-01-15T10:22:00Z"
   }

8. DOWNSTREAM USE
   ↓
   compute_occupancy_score() will query these events
   detect_unexpected_presence() will analyze patterns
   """

# ==============================================================================

# FLOW 2: ZONE READINESS SNAPSHOT COMPUTATION (Module E)

# ==============================================================================

"""
┌─────────────────────────────────────────────────────────────────────┐
│ ZONE READINESS SNAPSHOT COMPUTATION FLOW │
└─────────────────────────────────────────────────────────────────────┘

1. TRIGGER
   ↓
   POST /zones/uuid-or1/snapshot

2. SNAPSHOT SERVICE (services/snapshot_service.py)
   ↓
   snapshot_svc.compute_and_save_snapshot(zone_id)

3. INVOKE MODULE A: OCCUPANCY INTELLIGENCE
   ↓
   occupancy_svc.compute_occupancy_score(zone_id)

   Queries:

   - SELECT COUNT(\*) FROM occupancy_events
     WHERE zone_id = ? AND event_type = 'ENTRY'
   - SELECT COUNT(\*) FROM occupancy_events
     WHERE zone_id = ? AND event_type = 'EXIT'
   - SELECT \* FROM appointments
     WHERE zone_id = ? AND scheduled_start >= NOW()

   Returns: occupancy_score = 85.0 (5 people in 5-person room)

4. INVOKE MODULE B: MACHINE READINESS INTELLIGENCE
   ↓
   machine_svc.compute_machine_score(zone_id)

   Queries:

   - SELECT \* FROM machines WHERE zone_id = ?
   - COUNT where current_state = 'READY'
   - SELECT \* FROM machine_state_events
     WHERE zone_id = ? AND event_time > NOW() - 1 HOUR

   Returns: machine_score = 90.0 (9/10 machines ready, stable)

5. INVOKE MODULE C: HUMAN AVAILABILITY INTELLIGENCE
   ↓
   human_svc.compute_staff_score(zone_id)

   Queries:

   - SELECT \* FROM human_shifts
     WHERE zone_id = ? AND shift_start <= NOW() AND shift_end >= NOW()
   - SELECT \* FROM human_resources h
     WHERE h.current_state = 'ON_DUTY'
   - SELECT \* FROM human_state_events
     WHERE zone_id = ? AND event_time > NOW() - 8 HOURS

   Returns: staff_score = 75.0 (2/3 required staff present)

6. AGGREGATE SCORES
   ↓
   machine_score = 90.0
   staff_score = 75.0
   occupancy_score = 85.0

   Average = (90 + 75 + 85) / 3 = 83.3

7. DETERMINISTIC RULE ENGINE
   ↓
   if avg_score >= 85:
   risk_level = RiskLevel.LOW
   readiness_level = ZoneReadinessLevel.READY
   elif avg_score >= 70:
   risk_level = RiskLevel.MEDIUM
   readiness_level = ZoneReadinessLevel.DEGRADED
   else:
   risk_level = RiskLevel.HIGH
   readiness_level = ZoneReadinessLevel.NOT_READY

   Result: risk_level = MEDIUM, readiness_level = DEGRADED

8. PERSIST IMMUTABLE SNAPSHOT
   ↓

   # PLACEHOLDER: INSERT INTO zone_readiness_snapshots (

   # snapshot_id, zone_id, machine_score, staff_score,

   # occupancy_score, risk_level, readiness_level,

   # created_at, metadata

   # ) VALUES (...)

   Database record:

   | snapshot_id | zone_id  | machine_score | staff_score | occupancy_score | risk_level | readiness_level |
   | ----------- | -------- | ------------- | ----------- | --------------- | ---------- | --------------- |
   | uuid-snap-1 | uuid-or1 | 90.0          | 75.0        | 85.0            | MEDIUM     | DEGRADED        |

9. API RESPONSE
   ↓
   {
   "success": true,
   "snapshot_id": "uuid-snap-1",
   "readiness_level": "DEGRADED",
   "risk_level": "MEDIUM",
   "scores": {
   "machine": 90.0,
   "staff": 75.0,
   "occupancy": 85.0
   }
   }

10. DOWNSTREAM
    ↓
    Snapshot now available for: - AI predictions (Module F) - Action recommendations (Module G) - Audit trail (all snapshots immutable)
    """

# ==============================================================================

# FLOW 3: AI PREDICTION → RECOMMENDATION → APPROVAL → EXECUTION (F→G→H→I)

# ==============================================================================

"""
┌─────────────────────────────────────────────────────────────────────┐
│ PREDICTION → RECOMMENDATION → APPROVAL → EXECUTION │
└─────────────────────────────────────────────────────────────────────┘

STEP 1: AI PREDICTION (Module F)
↓
POST /zones/uuid-or1/predict?lookahead_hours=4

AIPredictionService.predict_zone_readiness(zone_id, lookahead_hours=4)

Inputs:

- Latest snapshot: {machine: 90, staff: 75, occupancy: 85}
- Historical snapshots (past 24h)
- Schedule windows

AI Logic:

- average_score = 83.3
- 83.3 >= 80 && trend stable → READY, confidence HIGH
- OR
- 83.3 < 85 && trend declining → DEGRADED, confidence MEDIUM

Result: predicted_state = DEGRADED, confidence = MEDIUM

STEP 2: ACTION RECOMMENDATION (Module G)
↓
POST /zones/uuid-or1/recommendations

RecommendationService.generate_recommendations(zone_id)

Rules checked:

1.  Risk level == MEDIUM → MACHINE_STANDBY
2.  AI predicted DEGRADED → ENERGY_REDUCTION
3.  staff_score < 60 → STAFF_ALERT

Generated:

- Recommendation 1: MACHINE_STANDBY (requires_approval=true)
- Recommendation 2: ENERGY_REDUCTION (requires_approval=true)
- Recommendation 3: STAFF_ALERT (requires_approval=false)

Persisted to ACTION_RECOMMENDATIONS table

STEP 3: HUMAN APPROVAL (Module H)
↓
POST /actions/approve
{
"recommendation_id": "uuid-rec-1",
"human_id": "uuid-surgeon-123",
"approve": true,
"notes": "Approved by Dr. Smith. Energy reduction safe."
}

ApprovalService.approve_action()

Creates approval record:

| approval_id | recommendation_id | human_id         | status   | approval_time       |
| ----------- | ----------------- | ---------------- | -------- | ------------------- |
| uuid-app-1  | uuid-rec-1        | uuid-surgeon-123 | APPROVED | 2026-01-15 10:25:00 |

STEP 4: ACTION EXECUTION (Module I)
↓
POST /actions/execute?recommendation_id=uuid-rec-1&approval_id=uuid-app-1

ExecutionService.execute_action(
recommendation_id,
approval_id,
result_details
)

Executes:

- Call energy management API
- Reduce power draw to 80%
- Return result: "Power reduced by 20%"

Creates immutable execution log:

| execution_id | recommendation_id | approval_id | status    | executed_at         | completed_at        | result_details       |
| ------------ | ----------------- | ----------- | --------- | ------------------- | ------------------- | -------------------- |
| uuid-exe-1   | uuid-rec-1        | uuid-app-1  | COMPLETED | 2026-01-15 10:25:30 | 2026-01-15 10:25:35 | {power_reduced: 20%} |

STEP 5: AUDIT TRAIL
↓
GET /zones/uuid-or1/execution-history

Returns all execution logs for zone
Complete forensic record of:

- What action was taken
- When it was taken
- By whom (human) or by system
- What the result was
- All immutable
  """

# ==============================================================================

# FLOW 4: SAFETY ENFORCEMENT EXAMPLE (Module B)

# ==============================================================================

"""
┌─────────────────────────────────────────────────────────────────────┐
│ MACHINE STATE CHANGE WITH SAFETY CONSTRAINTS │
└─────────────────────────────────────────────────────────────────────┘

SCENARIO: Someone tries to shutdown life-support machine

Request:
POST /machine-events
{
"machine_id": "uuid-ventilator-1",
"zone_id": "uuid-or1",
"new_state": "STANDBY"
}

Service Layer Check (Module B):
↓
machine = machines_repo.get_machine_by_id(uuid-ventilator-1)

if machine.is_life_support == true and new_state != READY:
raise ValueError(
"Life-support machine cannot transition to {new_state}. "
"Requires manual approval."
)

Response: ❌ ERROR 400
{
"error": "Life-support machine cannot transition to STANDBY. "
"Requires manual approval."
}

SAFETY ENFORCED AT SCHEMA LEVEL
↓
Future enhancement: Add life_support_approvals table
for explicit authorization of life-support changes

---

SCENARIO 2: Redundancy group constraint

Machine group = [Ventilator-A (READY), Ventilator-B (READY)]

Request: Shutdown Ventilator-B

Service Layer Check:
↓
group_machines = machines_repo.get_redundancy_group_machines("critical")
ready_count = count where current_state == READY

if ready_count <= 1 and new_state != READY:
raise ValueError(
"Redundancy group requires ≥1 READY machine. "
"Cannot transition machine to {new_state}."
)

Response: ❌ ERROR 400
{
"error": "Redundancy group requires ≥1 READY machine. "
"Cannot transition Ventilator-B to STANDBY."
}

SAFETY ENFORCED AT SCHEMA LEVEL
↓
Automatic protection: schema constraints prevent human error
"""

# ==============================================================================

# FLOW 5: PLAN-EXECUTION MISMATCH DETECTION (Module D)

# ==============================================================================

"""
┌─────────────────────────────────────────────────────────────────────┐
│ PLAN-EXECUTION MISMATCH DETECTION (Module D) │
└─────────────────────────────────────────────────────────────────────┘

SCHEDULED PLAN:
Operating Room 1 scheduled for 2 surgeries 10:00-11:30, 12:00-13:00
Expected occupancy: 2 people

REALITY AT 10:15:
Occupancy log shows: 5 people in room
Occupancy events: [ENTRY (5x), EXIT (0x)]

DETECTION:
↓
actual_occupancy = 5
expected_occupancy = 2 # from appointments
mismatch = abs(5 - 2) = 3 > tolerance(1)

detect_plan_execution_mismatch() returns: TRUE

RESPONSE:
↓
This mismatch is flagged as a risk indicator

Can trigger:

- Lower occupancy_score (conservative estimate)
- Alert to planning staff
- Recommendation to investigate

BENEFIT:
↓
Catches errors early:

- Room double-booked?
- Wrong occupant in room?
- Emergency requiring more staff?

System becomes aware of reality vs. plan discrepancy
"""

# ==============================================================================

# COMPLETE END-TO-END TIMELINE EXAMPLE

# ==============================================================================

"""
┌─────────────────────────────────────────────────────────────────────┐
│ COMPLETE SYSTEM EXECUTION TIMELINE │
└─────────────────────────────────────────────────────────────────────┘

TIME EVENT MODULE

10:00 Doctor enters OR1 (RFID detected) Physical world
POST /occupancy-events
├─ Persists to OCCUPANCY_EVENTS A (Occupancy)

10:05 Ventilator transitions STANDBY→READY Physical world
POST /machine-events
├─ Queries: is_life_support? B (Machines)
├─ Checks: redundancy group OK? B (Machines)
├─ Persists to MACHINE_STATE_EVENTS B (Machines)

10:10 Staff member clocks in for shift Physical world
POST /human-state-events
├─ Persists to HUMAN_STATE_EVENTS C (Human)

10:15 Scheduled snapshot computation E (Snapshot)
POST /zones/{zone_id}/snapshot
├─ Calls occupancy_svc.compute_occupancy_score()
├─ Calls machine_svc.compute_machine_score()
├─ Calls human_svc.compute_staff_score()
├─ Applies rule engine
├─ Persists ZONE_READINESS_SNAPSHOT

10:16 AI prediction triggered F (AI)
POST /zones/{zone_id}/predict
├─ Queries: latest snapshot
├─ Queries: snapshot history (24h)
├─ Predicts state (READY/DEGRADED/NOT_READY)
├─ Persists AI_PREDICTIONS

10:17 Recommendation engine runs G (Recommendation)
POST /zones/{zone_id}/recommendations
├─ Checks: risk_level thresholds
├─ Checks: AI prediction
├─ Generates ACTION_RECOMMENDATIONS

10:18 Doctor approves energy reduction H (Approval)
POST /actions/approve
├─ Updates ACTION_APPROVALS status
├─ Immutable approval record

10:19 Action executes I (Execution)
POST /actions/execute
├─ Calls external energy API
├─ Persists ACTION_EXECUTION_LOG

10:20 Audit trail available I (Audit)
GET /zones/{zone_id}/execution-history
├─ Returns: all actions taken
├─ With approval info
├─ With execution results

FORENSIC RECORD COMPLETE
↓
Can show: - What happened (events) - Why it happened (snapshots, predictions) - Who approved it (approvals) - What was executed (execution log)
"""

# ==============================================================================

# CONFIGURATION EXAMPLE

# ==============================================================================

"""
Environment variables control behavior:

SNAPSHOT_INTERVAL_SECONDS=300
→ Snapshots computed every 5 minutes

AI_LOOKAHEAD_HOURS=4
→ AI predicts 4 hours in future

RISK_THRESHOLD_CRITICAL=0.85
→ Average score < 85 → some risk
RISK_THRESHOLD_HIGH=0.65
→ Average score < 65 → high risk
RISK_THRESHOLD_MEDIUM=0.45
→ Average score < 45 → medium risk

These thresholds drive the rule engine in Module G
"""
