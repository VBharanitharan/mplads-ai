"""Module 3: feature engineering. See docs/FEATURES.md for formulas, purpose and limitations."""
from __future__ import annotations
import numpy as np
import pandas as pd
from .common import parse_asset_info

def build_features(works: pd.DataFrame, payments: pd.DataFrame, progress: pd.DataFrame,
                   evidence: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    f = works.set_index("work_id").copy()
    ai = f["asset_info"].map(parse_asset_info)
    f["special_spec"] = ai.map(lambda d: d.get("special_specification"))
    f["delay_reason"] = ai.map(lambda d: d.get("delay_reason"))
    f["phase"] = ai.map(lambda d: d.get("phase"))
    f["terrain"] = f["terrain"].fillna("unknown")
    sanc = f["sanctioned_amount"].where(f["sanctioned_amount"] > 0)
    # payments
    if len(payments):
        p = payments.copy(); p["amount"] = pd.to_numeric(p["amount"], errors="coerce")
        f["payment_total"] = p.groupby("work_id")["amount"].sum()
        rem = p["remarks"].fillna("").str.lower()
        adv = p["payment_type"].eq("advance")
        proc = adv & rem.str.contains("procure")
        f["adv_plain"] = p[adv & ~proc].groupby("work_id")["amount"].sum()
        f["adv_proc"] = p[proc].groupby("work_id")["amount"].sum()
    for c in ["payment_total", "adv_plain", "adv_proc"]:
        if c not in f: f[c] = np.nan
    f["has_payments"] = f["payment_total"].notna()
    f[["adv_plain", "adv_proc"]] = f[["adv_plain", "adv_proc"]].fillna(0)
    f["paid_ratio"] = f["payment_total"] / sanc
    f["expenditure_ratio"] = f["expenditure"] / sanc
    f["progress_frac"] = f["physical_progress"] / 100.0
    f["adv_plain_ratio"] = f["adv_plain"] / sanc
    f["adv_proc_ratio"] = f["adv_proc"] / sanc
    f["payment_progress_gap"] = f["paid_ratio"].fillna(f["expenditure_ratio"]) - f["progress_frac"]
    f["cost_per_unit"] = (f["sanctioned_amount"] / f["quantity"]).where(f["quantity"] > 0)
    # timeline
    f["planned_duration_days"] = (f["expected_completion_date"] - f["start_date"]).dt.days
    f["completed"] = f["actual_completion_date"].notna() | (f["physical_progress"] >= 100)
    end = f["actual_completion_date"].fillna(pd.Timestamp(as_of))
    f["delay_days"] = (end - f["expected_completion_date"]).dt.days.astype("float")
    f.loc[f["completed"] & f["actual_completion_date"].isna(), "delay_days"] = np.nan  # completion date unknown/invalid
    f["not_started"] = f["start_date"] > pd.Timestamp(as_of)
    # progress updates
    if len(progress):
        pu = progress.copy(); pu["updated_on"] = pd.to_datetime(pu["updated_on"], errors="coerce")
        g = pu.groupby("work_id")["updated_on"]
        f["last_update"] = g.max(); f["update_count"] = g.count()
    else:
        f["last_update"] = pd.NaT; f["update_count"] = 0
    f["update_count"] = f["update_count"].fillna(0)
    ref = f["last_update"].fillna(f["start_date"])
    f["days_since_update"] = (pd.Timestamp(as_of) - ref).dt.days
    span = ((f["last_update"] - f["start_date"]).dt.days.clip(lower=30)) / 30
    f["updates_per_month"] = f["update_count"] / span
    # evidence
    f["evidence_count"] = evidence.groupby("work_id").size() if len(evidence) else 0
    f["evidence_count"] = f["evidence_count"].fillna(0)
    f["evidence_completeness"] = (f["evidence_count"] / np.where(f["completed"], 3, 2)).clip(upper=1)
    return f

FEATURE_CATALOGUE = [
    ("paid_ratio", "sum(payments)/sanctioned", "payment engine", "Needs payment rows; advances/milestones are legitimate"),
    ("payment_progress_gap", "paid_ratio - progress/100", "payment engine", "Not expected to be zero; milestone/advance schedules differ"),
    ("cost_per_unit", "sanctioned/quantity", "cost engine", "Only comparable within category+unit(+terrain); ignores material price shifts"),
    ("delay_days", "(actual or as_of) - expected completion", "delay engine", "Rule-based; not a prediction"),
    ("days_since_update", "as_of - latest progress update", "stagnation", "Depends on reporting discipline"),
    ("update_count / updates_per_month", "count and rate of progress updates", "stagnation", "Low rate may be a reporting issue"),
    ("evidence_completeness", "evidence_count / expected (3 done, 2 ongoing)", "data quality / evidence", "Arbitrary expected counts; prototype"),
    ("adv_plain_ratio, adv_proc_ratio", "advance payments / sanctioned", "payment engine", "Classified from payment_type and remarks text"),
]
