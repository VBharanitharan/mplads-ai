# MPLADS Works Transparency Portal + AI Investigation Support (prototype)

Decision-support layer for reviewing MPLADS-style works data. **It does not replace eSAKSHI and is NOT integrated with it.** All bundled data is **synthetic**. The system never declares anyone fraudulent: AI flags anomalies → the system shows evidence → authorised humans verify → decisions are audited. Risk scores are *review priorities*, not fraud probabilities.

## What works today (see docs/ROADMAP.md for full status)
Public transparency portal (search, map, statistics) · IoT asset monitoring (simulated devices) · Synthetic data + ground truth · CSV/XLSX upload & validation · data-quality summary · 4 detection engines + evidence checks (reused/edited photos via perceptual hash, geotag, timestamps) · photo evidence gallery · plain-language issue explanations · explainable risk aggregation · investigation queue · case workflow · hash-chained audit · RBAC · React UI · evaluation harness.
**Not built yet:** vendor engine, maps, public portal, real photo upload/storage, Alembic, remaining roles. Photos in the demo are procedurally drawn *illustrations*, not real photographs and not generative-AI images.

## Quick start (local, no Docker; uses SQLite)
Requirements: Python 3.11+, Node 20+.
```bash
cd backend
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q                                        # 33 tests
uvicorn app.main:app --reload --port 8000                  # http://localhost:8000/docs
# second terminal
cd frontend && npm install && npm run dev                  # http://localhost:5173
```
Sign in as `admin@mplads.test` (password `ChangeMe!123` unless you set `DEMO_PASSWORD`), go to **Data & evaluation → Load simulated data → Run detection**, then open the **Investigation queue**.
Other demo users: `auditor@mplads.test`, `officer.chennai@mplads.test` (one per simulated district, see `app/main.py`). Demo accounts are for the prototype only — set `SEED_DEMO_USERS=false` and a strong `SECRET_KEY` for anything else.

See **docs/TESTING.md** (test everything) and **docs/DEPLOY.md** (Docker and server).

Public portal: `/`. Officer login: `/login`, then `/app`.

## Docker (PostgreSQL) — written but not yet run by the author
```bash
cp .env.example .env   # edit secrets
docker compose up --build   # web http://localhost:8080, API http://localhost:8000/docs
```

## Useful commands
```bash
python -m simulation.generate --seed 42 --out simulation/data/seed42   # regenerate synthetic CSVs (run from repo root)
python backend/scripts/evaluate.py                                      # seed 42 (dev) + seed 7 (held-out) metrics
python backend/scripts/export_schema.py                                 # regenerate PostgreSQL schema SQL
```
Upload your own data via the UI or `POST /api/datasets/upload` (multipart: `works` required; optional `payments`, `progress_updates`, `evidence`, `districts`). Column names follow `simulation/data/seed42/*.csv`; missing columns/values are tolerated.

## Layout
`backend/analytics/` pure-Python detection (validation, features, engines, aggregation, evaluation) · `backend/app/` FastAPI, models, RBAC, workflow, audit · `simulation/` generator · `frontend/` React UI · `docs/` architecture, features, evaluation, roadmap.

## Security notes
JWT auth (HS256) with PBKDF2 password hashes; district-scoped queries; out-of-scope IDs return 404; file uploads limited to csv/xlsx and size-capped; audit log is append-only and hash-chained. Before real use: HTTPS, secrets management, rate limiting/lockout on login, token refresh/revocation, PostgreSQL role separation, formal security review.

## Create a user (when `SEED_DEMO_USERS=false`)
```bash
docker compose exec -T api python - <<'PYEND'
from app.core.db import SessionLocal
from app.core.security import hash_password
from app import models as m
with SessionLocal() as db:
    db.add(m.User(name="Admin", email="you@example.org", password_hash=hash_password("A-strong-password"), role="central_admin")); db.commit()
PYEND
```
