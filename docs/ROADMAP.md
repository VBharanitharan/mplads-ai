# Roadmap & status

| Item | Status |
|---|---|
| Synthetic dataset + ground truth + generator | **Done, tested** |
| Upload (CSV/XLSX), validation, data-quality summary | **Done, tested** (works file + optional payments/progress/evidence/districts) |
| Features | **Done** (docs/FEATURES.md) |
| Engines 1-4 (duplicate/split, cost, payment, delay) | **Done, tested on synthetic data** |
| Evidence checks: identical file hash, visually near-identical photos (perceptual hash), geotag far from site, photo dated before start | **Done, tested** (subset of Engine 6; simulated illustrations only) |
| Evidence Review page + photo gallery with side-by-side comparison, access-controlled image endpoint | **Done, tested (API); UI not visually verified** |
| Plain-language issue explanations (what it means / may be innocent if / what to check) | **Done, tested (API)** |
| Risk aggregation, explainable alerts, versioned config | **Done, tested** |
| Evaluation harness | **Done** (synthetic only) |
| Auth, 3-role RBAC (admin / district officer / auditor) | **Done, tested** |
| Case workflow, notes, assignment, feedback confirmation | **Done, tested** |
| Hash-chained audit trail | **Done, tested** |
| Frontend: login, dashboard, queue, case/work investigation, evidence review, data & evaluation, text-size control | **Built; type-checks and builds; NOT visually verified in a browser** |
| Docker Compose (Postgres + API + web) | **Written; NOT executed in the build environment** |
| PostgreSQL runtime | **Untested** (schema generated; tests ran on SQLite) |
| IoT asset-functionality engine, device/reading tables, Asset Monitoring page, sensor chart on the case page | **Done, tested (simulated devices only)** |
| Public transparency portal (home, works explorer + map, work page, statistics, about) | **Done, API tested; UI builds but not visually verified by the author** |
| Docker Compose on PostgreSQL | **Built and started by the user; data load confirmed working only after the Pillow fix** |
| Alembic migrations | Not started |
| Engine 5 vendor analysis & network graph | Not started |
| Engine 6 maps, photo-content analysis | Not started |
| Real photo upload/storage endpoint, work-list page, district dashboard, maps | Not started |
| Public portal on a separate DB schema/role; approved public photos | Not started (portal exists; DB separation is proposed) |
| Remaining RBAC roles (state officer, implementing agency, public) | Not started |
| Sentence-Transformers semantic similarity | Code path present, untested (TF-IDF used by default) |
