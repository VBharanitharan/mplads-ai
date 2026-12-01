# Evaluation (SYNTHETIC BENCHMARK ONLY)

These numbers describe behaviour on **simulated** data whose anomalies were injected by our own generator. They are **not** estimates of real-world fraud-detection performance.

Protocol: seed 42 was used while building; seed 7 (different size and scenario mix: 1,679 works, 322 anomalies) was run afterwards without further tuning. Reproduce with `python backend/scripts/evaluate.py`; full output in `docs/evaluation_results.json`.

| Engine (what is flagged) | Precision | Recall | F1 | FPR |
|---|---|---|---|---|
| Cost (unit cost far above comparable works) | 0.60 | 0.94 | 0.73 | 0.021 |
| Duplicate / split-work | 1.00 | 1.00 | 1.00 | 0.000 |
| Payment vs progress | 1.00 | 1.00 | 1.00 | 0.000 |
| Delay / stagnation | 0.82 | 1.00 | 0.90 | 0.007 |
| Evidence (reused/edited photos, geotag, dates) | 0.93 | 1.00 | 0.97 | 0.002 |
| IoT asset functionality (256 / 306 monitored works) | 1.00 | 1.00 | 1.00 | 0.000 |
| **Overall (alert rule)** | **0.88** | **0.99** | **0.93** | **0.032** |

Top-25 / 50 / 100 precision (seed 7): 0.92 / 0.88 / 0.92.

## How to read this honestly
- **Perfect scores (duplicate, payment, IoT) mean the injected patterns are easy**, not that the engines are perfect. Real data will be noisier.
- **False positives sit where expected:** costly legitimate works with no documentation (~70-77 % flagged), documented court-stay delays (~80 % — still flagged at reduced severity because the reference should be verified), and ~2 % of ordinary works from the cost distribution's tail.
- Legitimate cases that *are* documented (phased works, procurement advances, device maintenance, patchy connectivity) are mostly not flagged. That works partly because the generator and engines share the same documentation fields, a circularity synthetic data cannot remove.
- **IoT:** maintenance is damped to 0.25 (below the 0.30 alert threshold) because the device registry explicitly records it. Choosing 0.25 was a design decision we made *after* seeing the scenario; treat it as a configurable parameter.
- With the illustrative weights a single-engine anomaly cannot reach the Medium band, so cases open on "band above Low **or** any engine severity ≥ 0.30". Band-only alerting had ~0.5 % recall.
- Photo matching: a 256-bit perceptual hash, Hamming threshold 28. On the simulated illustrations: about one chance match per 7 million image pairs and 99.95 % of edited copies caught. **Real photographs need their own calibration.**
- Not evaluated: vendor engine (not built), robustness to real-data noise, calibration, officer workload.
