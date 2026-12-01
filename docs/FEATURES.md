# Feature catalogue (Module 3)

Implemented in `backend/analytics/features.py`. All features are computed per work from cleaned data (invalid values are nulled first, so they become "not evaluable" rather than signals).

| Feature | Formula | Used by | Limitation |
|---|---|---|---|
| `paid_ratio` | sum(payments) / sanctioned | Payment | Needs payment rows; falls back to reported expenditure |
| `expenditure_ratio` | expenditure / sanctioned | Payment (fallback) | Reported expenditure can be inconsistent (that is a data-quality issue) |
| `progress_frac` | physical_progress / 100 | Payment, Delay | Self-reported progress |
| `adv_plain_ratio`, `adv_proc_ratio` | advance payments / sanctioned; "procurement" advances split out by remark text | Payment | Text-based classification of remarks |
| `payment_progress_gap` | (paid or expenditure ratio) − progress_frac | Payment (reporting) | Not expected to be zero; milestone schedules differ |
| `cost_per_unit` | sanctioned / quantity | Cost | Comparable only within category + unit (+ terrain); time/material price shifts are NOT modelled |
| `planned_duration_days` | expected completion − start | Delay | |
| `delay_days` | (actual completion or as-of date) − expected completion; unknown if completed with no valid completion date | Delay | Rule-based, not a prediction |
| `days_since_update` | as-of − latest progress update (or start if none) | Delay (stagnation) | Reflects reporting discipline as much as site activity |
| `update_count`, `updates_per_month` | count / rate of progress updates | Reliability | |
| `evidence_count`, `evidence_completeness` | count; count / expected (3 completed, 2 ongoing) | Data quality | Expected counts are arbitrary prototype values |
| `special_spec`, `delay_reason`, `phase` | parsed from `asset_info` JSON | Cost / Delay / Duplicate damping | Only as good as what was documented |

Duplicate-engine signals (text fuzzy + TF-IDF/embedding similarity, geo distance, cost similarity, sanction-date gap, quantity similarity) are computed pairwise inside the engine and returned as evidence for every flagged pair.

Not yet implemented: vendor concentration metrics, work-description similarity as a reusable feature, geographic proximity features beyond the duplicate engine.

## IoT features (simulated)
| Feature | Formula | Used by | Limitation |
|---|---|---|---|
| `active_days / reported_days` | days with value >= metric threshold / days reported (last 30) | IoT engine | Seasonal or low-use assets look inactive |
| `coverage` | reported days / expected days since install | IoT engine (mild) | Reflects connectivity, not wrongdoing |
| `distance_km` | device registered position vs the work's site | IoT engine | Registration errors |
