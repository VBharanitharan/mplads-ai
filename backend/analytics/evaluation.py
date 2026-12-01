"""Evaluation against SIMULATED ground truth. Results describe the synthetic benchmark only and must never be
presented as real-world fraud-detection performance."""
from __future__ import annotations
import numpy as np, pandas as pd

ENGINE_TRUTH = {"cost": {"cost_outlier"}, "duplicate": {"duplicate", "split_work"}, "payment": {"payment_gap"},
                "delay": {"stalled_delay"}, "evidence": {"repeated_photo", "photo_location_mismatch"},
                "iot": {"iot_inactive", "iot_location_mismatch"}}

def _prf(y, p):
    y, p = np.asarray(y, bool), np.asarray(p, bool)
    tp, fp, fn, tn = (y & p).sum(), (~y & p).sum(), (y & ~p).sum(), (~y & ~p).sum()
    prec = tp / (tp + fp) if tp + fp else 0.0; rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"precision": round(float(prec), 3), "recall": round(float(rec), 3), "f1": round(float(f1), 3),
            "fpr": round(float(fp / (fp + tn)) if fp + tn else 0.0, 3), "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn)}

def evaluate(assess: pd.DataFrame, engine_results: pd.DataFrame, truth: pd.DataFrame, cfg: dict) -> dict:
    thr = cfg["engine_flag_threshold"]
    t = truth.set_index("work_id"); a = assess.set_index("work_id").join(t, how="inner")
    out = {"label": "SYNTHETIC BENCHMARK ONLY - not real-world performance", "n_works": int(len(a)), "engines": {}}
    for e, kinds in ENGINE_TRUTH.items():
        g = engine_results[(engine_results.engine == e) & engine_results.applicable].set_index("work_id").join(t, how="inner")
        out["engines"][e] = _prf(g.scenario_type.isin(kinds), g.severity >= thr) | {"evaluated_on": int(len(g))}
    flagged = a.alert
    out["overall_alert_rule"] = _prf(a.is_anomaly, flagged)
    out["overall_band_medium_plus_only"] = _prf(a.is_anomaly, a.band != "low")
    ranked = a.sort_values("score", ascending=False)
    out["top_k_precision"] = {str(k): round(float(ranked.head(k).is_anomaly.mean()), 3) for k in (25, 50, 100)}
    n_pos = int(a.is_anomaly.sum()); out["n_anomalies"] = n_pos
    out["recall_at_k"] = {str(k): round(float(ranked.head(k).is_anomaly.sum() / max(n_pos, 1)), 3) for k in (50, 100, 150)}
    out["per_scenario_flag_rate"] = {s: round(float(flagged[a.scenario_type == s].mean()), 3) for s in sorted(a.scenario_type.unique())}
    napp = engine_results[engine_results.applicable].groupby("work_id").size()
    out["detection_coverage_3plus_engines"] = round(float((napp.reindex(a.index).fillna(0) >= 3).mean()), 3)
    return out
