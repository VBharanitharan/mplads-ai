"""Explainable risk aggregation (Review Priority Score 0-100).

score = sum_e  weight_e * severity_e * (1 - discount if e is a weaker member of a correlated group)
 - severities below `severity_floor` are zeroed (no noise accumulation)
 - missing/not-applicable engines contribute 0 and are listed as not_evaluable (never imputed)
 - `coverage` = share of total weight whose engines were evaluable (separate from score)
 - `reliability` = contribution-weighted mean engine confidence (NOT a probability of anything)
ALERT RULE: a work is queued for review if its band is above Low OR any single engine severity >= engine_flag_threshold.
(Needed because with the illustrative weights a single-engine anomaly scores at most 25, i.e. always 'Low'.)
The score is a review-priority aid. It is not a probability of fraud and not a finding of wrongdoing.
"""
from __future__ import annotations
import pandas as pd

def band_of(score: float, bands: dict) -> str:
    if score < bands["medium"][0]: return "low"
    if score < bands["high"][0]: return "medium"
    if score < bands["critical"][0]: return "high"
    return "critical"

def aggregate(engine_results: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    W, floor, disc = cfg["weights"], cfg["severity_floor"], cfg["correlation_discount"]
    rows = []
    for wid, g in engine_results.groupby("work_id"):
        contrib, not_eval, reasons = {}, [], []
        for _, r in g.iterrows():
            e = r["engine"]
            if e not in W: continue
            if not r["applicable"]:
                not_eval.append(e); continue
            sev = r["severity"] if r["severity"] >= floor else 0.0
            contrib[e] = {"weight": W[e], "severity": round(sev, 3), "raw": round(W[e] * sev, 2), "adjusted": round(W[e] * sev, 2),
                          "confidence": round(r["confidence"], 2)}
            if sev > 0: reasons.append({"engine": e, "severity": round(sev, 3), "reasons": r["reasons"]})
        for grp in cfg["correlated_groups"]:
            active = sorted([e for e in grp if e in contrib and contrib[e]["raw"] > 0], key=lambda e: -contrib[e]["raw"])
            for e in active[1:]:
                contrib[e]["adjusted"] = round(contrib[e]["raw"] * (1 - disc), 2)
                contrib[e]["discount_applied"] = disc
        score = round(min(sum(v["adjusted"] for v in contrib.values()), 100.0), 1)
        evaluable_w = sum(W[e] for e in contrib)
        pos = [(v["adjusted"], v["confidence"]) for v in contrib.values() if v["adjusted"] > 0]
        rel = round(sum(a * c for a, c in pos) / sum(a for a, _ in pos), 2) if pos else None
        # engines with no result row at all (e.g. vendor engine not implemented yet)
        missing = [e for e in W if e not in set(g["engine"])]
        max_sev = max([v["severity"] for v in contrib.values()], default=0.0)
        band = band_of(score, cfg["bands"])
        alert = band != "low" or max_sev >= cfg["engine_flag_threshold"]
        rows.append({"work_id": wid, "score": score, "band": band, "alert": bool(alert), "max_severity": round(max_sev, 3),
                     "coverage": round(evaluable_w / sum(W.values()), 2), "reliability": rel,
                     "contributions": contrib, "reasons": reasons, "not_evaluable": sorted(set(not_eval)),
                     "engines_not_implemented": missing})
    return pd.DataFrame(rows)
