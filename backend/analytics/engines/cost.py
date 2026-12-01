"""Engine 2: contextual cost anomaly detection (robust statistics on log unit cost)."""
from __future__ import annotations
import numpy as np, pandas as pd
from ..common import result, clip01

LEVELS = [["category", "unit", "terrain", "district"], ["category", "unit", "terrain", "state"], ["category", "unit", "terrain"]]

def run(f: pd.DataFrame, cfg: dict) -> list[dict]:
    c = cfg["cost"]; out = []
    d = f[f["cost_per_unit"].notna() & f["unit"].notna() & f["category"].notna()].copy()
    d["lcpu"] = np.log(d["cost_per_unit"])
    stats = []
    for lv in LEVELS:
        g = d.groupby(lv)["lcpu"]
        s = pd.DataFrame({"n": g.count(), "med": g.median(),
                          "mad": g.apply(lambda x: np.median(np.abs(x - np.median(x))))})
        stats.append(s)
    for wid, r in f.iterrows():
        if wid not in d.index:
            out.append(result(wid, "cost", False, reasons=["Cost not evaluable: quantity/unit/cost missing or invalid"])); continue
        l = d.at[wid, "lcpu"]; chosen = None
        for i, lv in enumerate(LEVELS):
            key = tuple(r[k] for k in lv) if len(lv) > 1 else r[lv[0]]
            s = stats[i]
            if key in s.index and s.at[key, "n"] >= c["min_group"]:
                chosen = (i, lv, key, s.loc[key]); break
        if chosen is None:
            out.append(result(wid, "cost", False, reasons=["No comparison group with enough similar works"])); continue
        i, lv, key, s = chosen
        scale = max(1.4826 * s["mad"], 0.05)
        z = (l - s["med"]) / scale
        sev = clip01((z - c["z_start"]) / (c["z_full"] - c["z_start"]))
        med_cpu = float(np.exp(s["med"])); reasons = []
        if sev > 0:
            reasons.append(f"Unit cost {r['cost_per_unit']:,.0f}/{r['unit']} is {r['cost_per_unit']/med_cpu:.1f}x the group median "
                           f"({med_cpu:,.0f}/{r['unit']}); robust z={z:.1f}")
            if r.get("special_spec") and isinstance(r["special_spec"], str):
                sev *= c["special_spec_damping"]
                reasons.append(f"Documented special specification: '{r['special_spec']}' - verify it justifies the premium")
        grp = {"level": i, "by": lv, "key": [str(k) for k in (key if isinstance(key, tuple) else [key])], "n": int(s["n"]),
               "median_unit_cost": med_cpu, "robust_z": float(z)}
        conf = clip01(s["n"] / 30) * (1.0, 0.9, 0.8)[i]
        out.append(result(wid, "cost", True, sev, conf, reasons, {"cost_per_unit": float(r["cost_per_unit"]), "z": float(z)}, grp))
    return out
