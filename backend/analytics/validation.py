"""Module 2: data-quality validation. Produces issues + a data-quality score per work.

Data quality is deliberately kept SEPARATE from anomaly risk: nothing here feeds the risk score.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from .common import DATE_COLS, haversine_km

REQUIRED = ["name", "category", "district", "sanctioned_amount", "sanction_date"]
OPTIONAL = ["quantity", "unit", "vendor_id", "latitude", "longitude", "start_date", "expected_completion_date",
            "physical_progress", "agency"]
COMPLETENESS_FIELDS = REQUIRED + OPTIONAL
PENALTY = {"error": 15, "warning": 5, "info": 1}
INDIA_BBOX = (6.0, 38.0, 68.0, 98.0)  # lat_min, lat_max, lng_min, lng_max

def validate(works_raw: pd.DataFrame, payments: pd.DataFrame, evidence: pd.DataFrame,
             districts: pd.DataFrame | None, as_of: pd.Timestamp):
    w = works_raw.copy()
    issues: list[dict] = []
    def add(mask, field, code, sev, msg):
        for wid in w.loc[mask.fillna(False), "work_id"]:
            issues.append({"work_id": wid, "field": field, "rule_code": code, "severity": sev, "message": msg})
    for c in REQUIRED:
        if c in w: add(w[c].isna() | (w[c].astype(str).str.strip() == ""), c, "MISSING_REQUIRED", "error", f"Required field '{c}' is missing")
    for c in OPTIONAL:
        if c in w: add(w[c].isna(), c, "MISSING_OPTIONAL", "info", f"Optional field '{c}' is missing")
    add(w["work_id"].duplicated(keep=False), "work_id", "DUP_WORK_ID", "error", "Work ID appears more than once")
    key = w["name"].fillna("").astype(str) + "|" + w["district"].fillna("").astype(str) + "|" + w["sanctioned_amount"].fillna(0).astype(str) + "|" + w["sanction_date"].fillna("").astype(str)
    add(key.duplicated(keep=False) & ~w["work_id"].duplicated(keep=False), "record", "DUP_RECORD", "warning",
        "Another record has identical name, district, amount and sanction date")
    # dates
    d = w.copy()
    for c in DATE_COLS:
        if c in w:
            parsed = pd.to_datetime(w[c], errors="coerce"); d[c] = parsed
            add(w[c].notna() & parsed.isna(), c, "INVALID_DATE", "error", f"'{c}' is not a valid date")
    add(d["start_date"] < d["sanction_date"] - pd.Timedelta(days=1), "start_date", "DATE_ORDER", "warning", "Start date is before sanction date")
    add(d["expected_completion_date"] <= d["start_date"], "expected_completion_date", "DATE_ORDER", "error", "Expected completion is not after start date")
    add(d["actual_completion_date"] < d["start_date"], "actual_completion_date", "DATE_ORDER", "error", "Actual completion is before start date")
    add(d["actual_completion_date"] > as_of, "actual_completion_date", "FUTURE_DATE", "error", "Actual completion date is in the future")
    # numeric
    pr = pd.to_numeric(w["physical_progress"], errors="coerce")
    add(pr.notna() & ((pr < 0) | (pr > 100)), "physical_progress", "PROGRESS_RANGE", "error", "Physical progress is outside 0-100")
    for c in ["estimated_amount", "sanctioned_amount", "expenditure"]:
        add(pd.to_numeric(w[c], errors="coerce") < 0, c, "NEGATIVE_AMOUNT", "error", f"'{c}' is negative")
    q = pd.to_numeric(w["quantity"], errors="coerce")
    add(q <= 0, "quantity", "QUANTITY_INVALID", "error", "Quantity must be positive")
    add(q.notna() & w["unit"].isna(), "unit", "UNIT_MISSING", "warning", "Quantity given without a unit")
    sanc = pd.to_numeric(w["sanctioned_amount"], errors="coerce"); exp = pd.to_numeric(w["expenditure"], errors="coerce")
    add(exp > sanc * 1.05, "expenditure", "EXPENDITURE_GT_SANCTION", "warning", "Expenditure exceeds sanctioned amount by more than 5%")
    # payments vs expenditure
    if len(payments):
        ps = payments.groupby("work_id")["amount"].sum()
        tot = w["work_id"].map(ps)
        add(tot.notna() & ((tot - exp).abs() / exp.clip(lower=1) > 0.05), "expenditure", "PAYMENT_EXPENDITURE_MISMATCH", "warning",
            "Sum of payment records differs from reported expenditure by more than 5%")
    # coordinates
    lat = pd.to_numeric(w["latitude"], errors="coerce"); lng = pd.to_numeric(w["longitude"], errors="coerce")
    bad_range = lat.notna() & ~lat.between(-90, 90) | lng.notna() & ~lng.between(-180, 180)
    add(bad_range, "latitude", "COORD_RANGE", "error", "Coordinates are outside valid geographic range")
    outside = lat.notna() & lng.notna() & ~bad_range & ~(lat.between(INDIA_BBOX[0], INDIA_BBOX[1]) & lng.between(INDIA_BBOX[2], INDIA_BBOX[3]))
    add(outside, "latitude", "COORD_OUTSIDE_INDIA", "error", "Coordinates fall outside India's bounding box")
    if districts is not None and len(districts):
        dm = districts.set_index("district")
        dlat, dlng, rad = w["district"].map(dm["latitude"]), w["district"].map(dm["longitude"]), w["district"].map(dm["radius_km"])
        dist = pd.Series(haversine_km(lat.values, lng.values, dlat.values.astype(float), dlng.values.astype(float)), index=w.index)
        add(dist > rad, "latitude", "COORD_DISTRICT_MISMATCH", "warning", "Coordinates are far from the stated district's centre")
    # evidence
    done = (pr >= 100) | d["actual_completion_date"].notna()
    has_ev = w["work_id"].isin(evidence["work_id"]) if len(evidence) else pd.Series(False, index=w.index)
    add(done & ~has_ev, "evidence", "MISSING_EVIDENCE", "warning", "Completed work has no evidence records")
    if "completion_certificate" in w:
        add(done & ~w["completion_certificate"].fillna(False).astype(bool), "completion_certificate", "NO_COMPLETION_CERT", "info", "Completed work has no completion certificate")
    iss = pd.DataFrame(issues, columns=["work_id", "field", "rule_code", "severity", "message"])
    # DQ score per work
    pen = iss.assign(p=iss.severity.map(PENALTY)).groupby("work_id")["p"].sum() if len(iss) else pd.Series(dtype=float)
    validity = (100 - w["work_id"].map(pen).fillna(0)).clip(lower=0)
    comp = w[[c for c in COMPLETENESS_FIELDS if c in w]].notna().mean(axis=1)
    dq = pd.DataFrame({"work_id": w["work_id"], "completeness": comp.round(3), "validity": validity.round(1),
                       "dq_score": (0.6 * validity + 0.4 * comp * 100).round(1)})
    summary = {
        "n_works": int(len(w)), "n_issues": int(len(iss)),
        "works_with_errors": int(iss[iss.severity == "error"].work_id.nunique()) if len(iss) else 0,
        "works_needing_correction": int(iss[iss.severity.isin(["error"])].work_id.nunique()) if len(iss) else 0,
        "issues_by_rule": iss.groupby(["rule_code", "severity"]).size().reset_index(name="count").to_dict("records") if len(iss) else [],
        "field_completeness": {c: round(float(w[c].notna().mean()), 3) for c in COMPLETENESS_FIELDS if c in w},
        "mean_dq_score": round(float(dq.dq_score.mean()), 1),
    }
    return iss, dq, summary

def clean_for_engines(works: pd.DataFrame) -> pd.DataFrame:
    """Null out values that failed hard validity checks so engines treat them as 'not evaluable' rather than as signals."""
    w = works.copy()
    for c in DATE_COLS: w[c] = pd.to_datetime(w[c], errors="coerce")
    for c in ["physical_progress", "quantity", "latitude", "longitude", "estimated_amount", "sanctioned_amount", "expenditure"]:
        w[c] = pd.to_numeric(w[c], errors="coerce")
    w.loc[(w.physical_progress < 0) | (w.physical_progress > 100), "physical_progress"] = np.nan
    w.loc[w.quantity <= 0, "quantity"] = np.nan
    bad = ~(w.latitude.between(INDIA_BBOX[0], INDIA_BBOX[1]) & w.longitude.between(INDIA_BBOX[2], INDIA_BBOX[3]))
    w.loc[bad, ["latitude", "longitude"]] = np.nan
    # impossible timeline -> drop the contradictory completion date instead of treating it as a signal
    w.loc[w.actual_completion_date < w.start_date, "actual_completion_date"] = pd.NaT
    w.loc[w.expected_completion_date <= w.start_date, "expected_completion_date"] = pd.NaT
    return w
