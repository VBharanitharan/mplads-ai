# Architecture & design decisions

```
Public portal (React)  --no login-->  /api/public/*  (works table, whitelisted fields only)
Officer app (React)    --JWT-->  FastAPI  -->  SQLAlchemy  -->  PostgreSQL (SQLite for dev/tests)
                                                  |
                                      analytics/ (pure Python: validate -> features -> 6 engines incl. photo and IoT -> aggregate -> evaluate)
simulation/ (synthetic data + ground truth; never imported by analytics/)
```

Key decisions
1. **analytics/ has no web/DB imports.** It is unit-testable and evaluable without a server.
2. **Batch detection** (`POST /api/detection/run`); each run stores run id, config snapshot, data checksum and code version.
3. **Engine contract:** `{work_id, engine, applicable, severity 0-1, confidence 0-1, reasons[], evidence{}, comparison_group}`.
4. **Aggregation** (`analytics/aggregation.py`): `score = Σ weight × severity`, severities under the floor zeroed, weaker members of correlated groups ({payment, delay}, {cost, duplicate}) discounted 25 %, missing engines contribute 0 and reduce *coverage* (never imputed). Weights/floor/discount are configurable (`PUT /api/detection/config`, versioned, audited).
5. **Three separate indicators:** Review Priority Score, Evidence Reliability (+ signal coverage), Data Quality score.
6. **Alert rule.** With the illustrative weights a single-engine anomaly scores at most 25, i.e. always "Low" (band starts at 31). A case is therefore opened if band > Low **or** any engine severity ≥ 0.30. Without this rule band-only alerting had ~0.5 % recall on the synthetic benchmark. The rule and threshold are configurable.
7. **Cases keep a frozen `alert_snapshot`**; later runs never change it. Re-runs do not create a second case while one is open.
8. **Audit log** is append-only: SHA-256 hash chain (`/api/audit/verify`), ORM guards against update/delete, and PostgreSQL REVOKE/trigger statements are provided in `backend/sql/schema_postgres.sql` (commented; apply them in a real deployment).
9. **Feedback loop:** outcomes go to `review_feedback` with `validated=false`; a second reviewer must confirm. Nothing retrains automatically.
10. **RBAC:** `central_admin` (all), `district_officer` (own district only, enforced in queries; out-of-scope IDs return 404), `auditor` (read-only, audit/evaluation access).

Deviations from the original plan (honest list)
- Tables for states/agencies/work categories/vendors/milestones/sanctions are **not** separate yet: those values are columns on `works`. 19 tables exist.
- Schema is created with `create_all`; **Alembic migrations are not set up yet.** `backend/sql/schema_postgres.sql` is a generated reference.
- Evidence "provenance" is limited to SHA-256 + timestamps in records; no file upload endpoint yet.

## Added in the final iteration
- **IoT asset-functionality engine** (`analytics/engines/iot.py`): simulated devices (`devices`) with daily readings (`sensor_readings`) on completed works. Flags a work reported complete whose device shows almost no activity in the last 30 days, or a device registered away from the site. Patchy connectivity is only a mild note; registry status "maintenance" damps the signal. Works without devices are "not applicable".
- **Weights rebalanced to add IoT** (still total 100): cost 22, duplicate 22, payment 18, delay 13, vendor 8 (not built), evidence 7, IoT 10.
- **Public transparency portal** (`api/public.py`, `frontend/src/pages/public`): separate routes, no login, explicit field whitelist, rounded coordinates, per-IP rate limit, representative illustrations (not photos). A test asserts that no internal field names ever appear in public responses.
- **Officer area moved under `/app`**; the public site lives at `/`.
