"""Engine 6b: asset functionality from IoT monitoring devices (SIMULATED devices in this prototype).

For a work reported complete that has a registered device, compare what the device says with what the record claims:
  * activity: share of reporting days in the last 30 days with real activity (lighting hours, water flow, power use ...)
  * location: device registered position vs the work's recorded site
  * connectivity: how many days the device reported at all (only a mild, informational signal)
A quiet or silent sensor is something to CHECK (maintenance, outage, sensor fault, seasonal use), never proof of wrongdoing.
Works without a device are 'not applicable' (they simply reduce coverage).
"""
from __future__ import annotations
import numpy as np, pandas as pd
from ..common import result, clip01, haversine_km

def run(f: pd.DataFrame, devices: pd.DataFrame | None, readings: pd.DataFrame | None, cfg: dict, as_of: pd.Timestamp) -> list[dict]:
    c = cfg["iot"]; as_of = pd.Timestamp(as_of)
    if devices is None or len(devices) == 0:
        return [result(w, "iot", False, reasons=["No monitoring device attached to this work"]) for w in f.index]
    dev = devices.copy(); dev["installed_on"] = pd.to_datetime(dev["installed_on"], errors="coerce")
    rd = (readings.copy() if readings is not None and len(readings) else pd.DataFrame(columns=["device_id", "date", "value"]))
    rd["date"] = pd.to_datetime(rd["date"], errors="coerce"); rd["value"] = pd.to_numeric(rd["value"], errors="coerce")
    win_start = as_of - pd.Timedelta(days=c["window_days"] - 1)
    rd = rd[(rd["date"] >= win_start) & (rd["date"] <= as_of) & rd["value"].notna()]
    by_dev = {k: v for k, v in rd.groupby("device_id")}
    by_work = {k: v for k, v in dev.groupby("work_id")}
    out = []
    for wid, r in f.iterrows():
        ds = by_work.get(wid)
        if ds is None:
            out.append(result(wid, "iot", False, reasons=["No monitoring device attached to this work"])); continue
        if not r["completed"]:
            out.append(result(wid, "iot", False, reasons=["Work not yet reported complete, so asset activity is not checked"])); continue
        sev, reasons, devs, confs = 0.0, [], [], []
        for _, d in ds.iterrows():
            start = max(win_start, d["installed_on"]) if not pd.isna(d["installed_on"]) else win_start
            expected = (as_of - start).days + 1
            if expected < c["min_days"]: continue
            g = by_dev.get(d["device_id"]); reported = 0 if g is None else len(g)
            thr = c["active_threshold"].get(d["metric"], 1.0)
            active = 0 if g is None else int((g["value"] >= thr).sum())
            cov = reported / expected; dsev = 0.0
            km = None
            if not (pd.isna(d["latitude"]) or pd.isna(r["latitude"])):
                km = float(haversine_km(d["latitude"], d["longitude"], r["latitude"], r["longitude"]))
                if km > c["max_km"]:
                    dsev = max(dsev, 0.5); reasons.append(f"Device {d['device_id']} is registered {km:.1f} km from the recorded site of this work.")
            if reported < c["min_reports"]:
                dsev = max(dsev, 0.25); reasons.append(f"Device {d['device_id']} reported on only {reported} of the last {expected} days.")
            else:
                ratio = active / reported
                inact = clip01((0.5 - ratio) / 0.4)
                if inact > 0:
                    unit = d["unit"] if isinstance(d["unit"], str) else ""
                    txt = f"Device {d['device_id']} ({str(d['device_type']).replace('_', ' ')}) shows real activity on only {active} of {reported} reporting days in the last {c['window_days']} days, although the work is reported complete."
                    if d["status"] == "maintenance":
                        inact *= c["documented_damping"]; txt += f" Registry status: maintenance ({d['status_note']}) — verify the reference."
                    dsev = max(dsev, inact); reasons.append(txt)
                if cov < 0.5 and dsev < 0.25:
                    dsev = max(dsev, 0.25); reasons.append(f"Device {d['device_id']} reported on only {cov:.0%} of days (connectivity may be poor).")
            sev = max(sev, dsev)
            devs.append({"device_id": d["device_id"], "active_days": active, "reported_days": reported, "expected_days": int(expected), "coverage": round(cov, 2),
                         "distance_km": None if km is None else round(km, 2), "status": d["status"]})
            confs.append(0.5 + 0.3 * min(1, reported / 25) + (0.1 if cov >= 0.8 else 0))
        if not devs:
            out.append(result(wid, "iot", False, reasons=["Device installed too recently to assess"])); continue
        out.append(result(wid, "iot", True, sev, min(confs), reasons, {"devices": devs}))
    return out
