"""Engine 4: delay and stagnation. Explainable rules only - this is detection, NOT delay prediction."""
from __future__ import annotations
import numpy as np, pandas as pd
from ..common import result, clip01

def run(f: pd.DataFrame, cfg: dict, as_of: pd.Timestamp) -> list[dict]:
    c = cfg["delay"]; out = []
    for wid, r in f.iterrows():
        if pd.isna(r["start_date"]) or pd.isna(r["expected_completion_date"]) or not r["planned_duration_days"] or r["planned_duration_days"] <= 0:
            out.append(result(wid, "delay", False, reasons=["Timeline not evaluable: start/expected completion missing or inconsistent"])); continue
        if r["not_started"]:
            out.append(result(wid, "delay", False, reasons=["Work has not started yet"])); continue
        planned = r["planned_duration_days"]; reasons = []
        dd = 0 if pd.isna(r["delay_days"]) else max(r["delay_days"], 0)
        ratio = dd / planned
        delay_sev = clip01((ratio - c["ratio_start"]) / (c["ratio_full"] - c["ratio_start"]))
        if delay_sev > 0:
            when = "completed" if r["completed"] else "still incomplete"
            reasons.append(f"{int(dd)} days past expected completion ({ratio:.0%} of the {int(planned)}-day plan); work {when}")
        stag_sev = 0.0
        if not r["completed"]:
            stag_sev = clip01((r["days_since_update"] - c["stale_start_days"]) / (c["stale_full_days"] - c["stale_start_days"]))
            if stag_sev > 0:
                reasons.append(f"No progress update for {int(r['days_since_update'])} days while work is incomplete"
                               + (f" (progress {r['progress_frac']:.0%})" if not pd.isna(r["progress_frac"]) else ""))
        sev = max(delay_sev, stag_sev)
        if sev > 0 and isinstance(r["delay_reason"], str):
            sev *= c["documented_cause_damping"]
            reasons.append(f"Documented cause on record: '{r['delay_reason']}' - verify the reference")
        conf = 0.6 + (0.2 if r["update_count"] >= 2 else 0) + (0.2 if not pd.isna(r["progress_frac"]) else 0)
        out.append(result(wid, "delay", True, sev, conf, reasons,
                          {"delay_days": int(dd), "days_since_update": int(r["days_since_update"]), "planned_days": int(planned)}))
    return out
