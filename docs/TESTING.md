# How to test everything

## 0. Setup
Easiest: Docker (see DEPLOY.md). Without Docker you need Python 3.11+ and Node 20+:
```bash
cd backend && python -m venv .venv && source .venv/bin/activate     # Windows: py -m venv .venv ; .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000                           # API  http://localhost:8000/docs
cd ../frontend && npm install && npm run dev                        # Web  http://localhost:5173
```
Logins (password = `DEMO_PASSWORD`, default `ChangeMe!123`): `admin@mplads.test`, `auditor@mplads.test`, `officer.chennai@mplads.test` (one officer per district, e.g. `officer.dehradun@mplads.test`).

## A. Automated tests — 33 tests, ~80 s
`cd backend && python -m pytest -q` → expect **33 passed**. They cover:
| Area | What is checked |
|---|---|
| Generator | deterministic with a seed; all scenarios present; legitimate cases never labelled anomalies |
| Validation | each injected data error is caught; data errors do not create alerts |
| Engines | cost, payment, delay, duplicate/split, photo (identical + edited + geotag), IoT each find their scenario; documented advances/phases/maintenance are not flagged; missing signals never inflate scores; correlated signals discounted; scores reproducible; weights sum to 100 |
| Photo matching | renderer deterministic; edited copies close, different photos far; no chance collisions in the dataset |
| API / security | login required; district officers see only their district (404 otherwise); photo files access-controlled; illegal status jumps refused; reasons required; audit chain valid |
| Public portal | works with no login; **no internal field names appear in any public response**; flagged works look identical to others publicly; filters/search/status counts; SQL-injection string is harmless; coordinates rounded |
| IoT | summary/review endpoints, district scoping, device series on the work page, devices upload accepted |
`python backend/scripts/evaluate.py` (repo root) prints metrics for a development and a held-out seed.

## B. Manual checks — public portal (no login)
Open http://localhost:8080 (Docker) or :5173 (dev).
| Page | Check |
|---|---|
| Home | Hero search; four headline numbers; category cards with pictures; "how a work progresses"; recent completions; district chart |
| Works explorer | Filter by state/district/type/status/search; pagination; **Map** tab shows coloured dots (needs internet for map tiles; dots show without it); click a dot → details link |
| Work page | Money bar, progress, timeline, small map, **Print this page** |
| Statistics / About | Charts and plain explanations |
| Accessibility | Press Tab: "Skip to main content" appears; **A− / A / A+** change text size |
| Privacy | Nothing about risk, alerts, vendors or investigations appears anywhere |
Load data first: sign in as admin (below), **Load simulated data**, then refresh the public site.

## C. Manual checks — officer system (Officer login → /app)
| Feature | Steps | Expected |
|---|---|---|
| Roles | Sign in as admin, auditor, officer.chennai | Admin: Data & Evaluation tab; auditor: read-only; officer: only Chennai |
| Load + detect | Data & Evaluation → Load simulated data → Run detection | ~1,460 works; hundreds of alerts |
| Data quality | Same page | Issues by rule, mean DQ score |
| Queue | Investigation Queue | Search, filters, sort, pages; issue chips and headline per row |
| Plain-language case | Open a case | Summary, three indicators, "What we found" cards (may be innocent if… / what to check), score breakdown |
| Photos | Evidence Review | Reused/edited photos side by side; geotag/date badges |
| **Asset Monitoring (IoT)** | Asset Monitoring tab | Summary cards; flagged works with sensor charts and a dashed activity threshold; open the case → "Sensor readings" section |
| Workflow | Assign → under review → false positive without reason | Reason demanded; invalid jumps refused; audit updates |
| Audit | Data & Evaluation, bottom card | "valid" |
| Evaluation | Evaluate latest run | Table labelled SYNTHETIC BENCHMARK ONLY |
| Upload | Upload `simulation/data/seed42/works.csv` | Validation summary; wrong file types rejected |

## D. Quick API checks
```bash
curl http://localhost:8000/api/public/summary                         # no login needed
curl "http://localhost:8000/api/public/works?status=Completed&page_size=2"
T=$(curl -s -X POST localhost:8000/api/auth/login -H 'content-type: application/json' -d '{"email":"admin@mplads.test","password":"ChangeMe!123"}' | python -c "import sys,json;print(json.load(sys.stdin)['token'])")
curl -X POST localhost:8000/api/datasets/load-simulated -H "Authorization: Bearer $T"
curl -X POST localhost:8000/api/detection/run -H "Authorization: Bearer $T"
curl localhost:8000/api/iot/summary -H "Authorization: Bearer $T"
```
Not yet verified by the author: the UI in a browser, Docker on every platform, and PostgreSQL under load.
