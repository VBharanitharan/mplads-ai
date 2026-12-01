"""Engine 3: payment-progress discrepancy. Documented advances/milestones are allowed for before flagging."""
from __future__ import annotations
import numpy as np, pandas as pd
from ..common import result, clip01

def run(f: pd.DataFrame, cfg: dict) -> list[dict]:
    c = cfg["payment"]; out = []
    for wid, r in f.iterrows():
        sanc = r["sanctioned_amount"]
        if not sanc or sanc <= 0 or pd.isna(r["progress_frac"]):
            out.append(result(wid, "payment", False, reasons=["Payment-progress check not evaluable: sanction or progress missing/invalid"])); continue
        paid = r["paid_ratio"] if r["has_payments"] else r["expenditure_ratio"]
        if pd.isna(paid):
            out.append(result(wid, "payment", False, reasons=["No payment or expenditure data"])); continue
        adv = min(r["adv_plain_ratio"], c["plain_advance_cap"]) + min(r["adv_proc_ratio"], c["procurement_advance_cap"])
        allowed = r["progress_frac"] + adv + c["tolerance"]
        excess = paid - allowed
        sev = clip01(excess / c["excess_full"]); reasons = []
        if paid > 1.05:
            sev = 1.0; reasons.append(f"Payments are {paid:.0%} of the sanctioned amount (exceed sanction)")
        elif sev > 0:
            reasons.append(f"Paid {paid:.0%} of sanction while physical progress is {r['progress_frac']:.0%}; "
                           f"documented advances explain {adv:.0%} and tolerance {c['tolerance']:.0%}")
        elif adv > 0 and paid > r["progress_frac"] + c["tolerance"]:
            reasons.append(f"Payment ahead of progress but covered by documented advance ({adv:.0%} of sanction)")
        conf = 0.5 + (0.2 if r["has_payments"] else 0) + (0.2 if r["update_count"] >= 2 else 0)
        out.append(result(wid, "payment", True, sev, conf, reasons,
                          {"paid_ratio": float(paid), "progress": float(r["progress_frac"]), "documented_advance": float(adv)}))
    return out
