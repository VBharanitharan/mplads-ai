"""Basic evidence-consistency checks (subset of planned Engine 6).

Checks per work, from the evidence records:
  1. identical file hash (sha256) attached to another work
  2. visually near-identical picture on another work (perceptual difference-hash, Hamming distance <= threshold)
  3. photo geotag far from the work's recorded site
  4. photo timestamp well before work start
Classical image hashing only - no neural model. It does NOT claim photos prove completion, quality or fraud:
reused photos can have innocent causes (e.g. a shared site, a template image, a clerical upload error).
"""
from __future__ import annotations
import numpy as np, pandas as pd
from ..common import result, haversine_km

_LUT = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)

def _bytes(h):
    try: return np.frombuffer(bytes.fromhex(h), dtype=np.uint8)
    except Exception: return None

def near_matches(ev: pd.DataFrame, max_dist: int):
    """Return {work_id: [(other_work, distance, kind)]} for pairs of photos on DIFFERENT works."""
    d = ev[ev["phash"].notna()].reset_index(drop=True) if "phash" in ev else ev.iloc[0:0]
    arrs = [_bytes(h) for h in d.get("phash", [])]
    keep = [i for i, a in enumerate(arrs) if a is not None and len(a) == len(arrs[0])] if arrs else []
    out: dict[str, list] = {}
    if not keep: return out
    M = np.stack([arrs[i] for i in keep]); works = d.loc[keep, "work_id"].to_numpy(); sha = d.loc[keep, "sha256"].to_numpy()
    for i in range(len(M)):
        dist = _LUT[M[i + 1:] ^ M[i]].sum(axis=1)
        for j in np.nonzero(dist <= max_dist)[0] + i + 1:
            if works[j] == works[i]: continue
            kind = "identical" if sha[i] == sha[j] else "near_identical"
            out.setdefault(works[i], []).append((works[j], int(dist[j - i - 1]), kind))
            out.setdefault(works[j], []).append((works[i], int(dist[j - i - 1]), kind))
    return out

def run(f: pd.DataFrame, evidence: pd.DataFrame, cfg: dict) -> list[dict]:
    c = cfg["evidence"]; slack = pd.Timedelta(days=c["pre_start_slack_days"])
    ev = evidence.copy() if len(evidence) else pd.DataFrame(columns=["work_id", "sha256", "captured_at", "latitude", "longitude", "phash"])
    for col in ("phash", "latitude", "longitude"):
        if col not in ev: ev[col] = np.nan
    ev["captured_at"] = pd.to_datetime(ev["captured_at"], errors="coerce")
    shared = ev.groupby("sha256")["work_id"].nunique(); shared = set(shared[shared > 1].index)
    nm = near_matches(ev, c["phash_max_distance"])
    by_work = {k: v for k, v in ev.groupby("work_id")}
    out = []
    for wid, r in f.iterrows():
        e = by_work.get(wid)
        if e is None:
            out.append(result(wid, "evidence", False, reasons=["No evidence records (a data-quality matter, not a risk signal)"])); continue
        sev, reasons, evd = 0.0, [], {"matches": [], "far_photos": 0}
        for other, dist, kind in sorted(set(nm.get(wid, [])), key=lambda x: x[1])[:6]:
            evd["matches"].append({"other_work": other, "distance": dist, "kind": kind})
        idn = [m for m in evd["matches"] if m["kind"] == "identical"]; near = [m for m in evd["matches"] if m["kind"] == "near_identical"]
        if idn:
            sev = max(sev, 0.8); reasons.append(f"A photo attached to this work is the exact same file as a photo on work(s) {', '.join(sorted({m['other_work'] for m in idn}))}.")
        if near:
            sev = max(sev, 0.7); reasons.append(f"A photo looks almost identical (slightly edited or re-saved) to a photo on work(s) {', '.join(sorted({m['other_work'] for m in near}))}.")
        if not (pd.isna(r["latitude"]) or e["latitude"].isna().all()):
            ed = e.dropna(subset=["latitude", "longitude"])
            km = haversine_km(ed["latitude"].to_numpy(float), ed["longitude"].to_numpy(float), float(r["latitude"]), float(r["longitude"])) if len(ed) else np.array([])
            far = int((km > c["max_gps_km"]).sum()) if len(km) else 0
            if far:
                evd["far_photos"] = far; evd["max_km"] = round(float(km.max()), 1); sev = max(sev, 0.5)
                reasons.append(f"{far} photo(s) are geotagged up to {km.max():.1f} km from the recorded site of this work.")
        pre = e[e.captured_at < r["start_date"] - slack] if not pd.isna(r["start_date"]) else e.iloc[0:0]
        if len(pre):
            sev = max(sev, 0.4); reasons.append(f"{len(pre)} photo(s) are dated more than {slack.days} days before work started.")
        conf = 0.9 if (idn or near) else 0.6
        out.append(result(wid, "evidence", True, sev, conf, reasons, evd))
    return out
