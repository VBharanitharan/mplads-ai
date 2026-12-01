"""Synthetic MPLADS-style dataset generator with ground-truth labels.

ALL DATA PRODUCED HERE IS SIMULATED. Nothing represents real works, vendors or
fraud. District names/centroids are approximate and used only for realism.

Usage (from repo root):
    python -m simulation.generate --seed 42 --out simulation/data/seed42
"""
from __future__ import annotations
import argparse, hashlib, json, os
from dataclasses import dataclass
import numpy as np
import pandas as pd
from .render import phash_of

AS_OF = pd.Timestamp("2026-03-31")   # fixed "today" of the simulated world (reproducibility)

# name, state, lat, lng, cost multiplier, P(hilly terrain)
DISTRICTS = [
    ("Chennai", "Tamil Nadu", 13.08, 80.27, 1.15, 0.0),
    ("Tiruvallur", "Tamil Nadu", 13.14, 79.91, 1.05, 0.05),
    ("Coimbatore", "Tamil Nadu", 11.00, 76.96, 1.00, 0.10),
    ("Nilgiris", "Tamil Nadu", 11.41, 76.69, 1.20, 0.90),
    ("Dehradun", "Uttarakhand", 30.32, 78.03, 1.10, 0.30),
    ("Pauri Garhwal", "Uttarakhand", 30.15, 78.78, 1.25, 0.90),
    ("Nainital", "Uttarakhand", 29.39, 79.45, 1.15, 0.70),
    ("Haridwar", "Uttarakhand", 29.95, 78.16, 1.00, 0.00),
]
RADIUS_KM = 25.0          # works are scattered inside this radius of the centroid
DISTRICT_CHECK_KM = 60.0  # radius used by the validator's admin-location check

# category: (noun, unit, median unit cost INR, sigma, qty lo, qty hi, duration lo, hi)
CATEGORIES = {
    "Road": ("CC road", "m", 9000, 0.22, 120, 600, 90, 240),
    "Drainage": ("storm water drain", "m", 6000, 0.22, 120, 600, 80, 200),
    "School": ("school classroom block", "sqm", 28000, 0.18, 40, 200, 150, 330),
    "Drinking Water": ("drinking water pipeline", "m", 1800, 0.22, 400, 2500, 100, 240),
    "Street Light": ("LED street lights", "nos", 25000, 0.18, 8, 60, 45, 120),
    "Community Hall": ("community hall", "sqm", 30000, 0.18, 60, 250, 180, 360),
    "Health": ("health sub-centre", "sqm", 32000, 0.18, 50, 160, 180, 330),
    "Bus Shelter": ("bus shelter", "nos", 180000, 0.18, 1, 6, 40, 100),
    "Culvert": ("culvert", "nos", 350000, 0.22, 1, 4, 60, 150),
    "Sanitation": ("community toilet block", "nos", 120000, 0.18, 2, 10, 60, 150),
}
PLACES = ["Gandhi Nagar", "Anna Nagar", "Periyar Colony", "Ambedkar Nagar", "Nehru Street",
          "Lake View", "Market Road", "Temple Street", "Station Road", "Shivaji Nagar",
          "Rajiv Colony", "Mill Road", "Hill Top", "River Bank", "Green Park", "Old Town",
          "New Extension", "Panchayat Road", "Vinayak Nagar", "Subhash Colony"]
# IoT: category -> (device type, metric, unit); typical healthy daily value range; "active day" threshold
IOT = {"Street Light": ("lighting_controller", "lit_hours", "h"), "Drinking Water": ("flow_meter", "flow_m3", "m3"),
       "School": ("power_meter", "kwh", "kWh"), "Health": ("power_meter", "kwh", "kWh"), "Community Hall": ("power_meter", "kwh", "kWh"),
       "Sanitation": ("water_meter", "water_use_l", "L")}
IOT_TYPICAL = {"lit_hours": (7, 11), "flow_m3": (5, 40), "kwh": (4, 30), "water_use_l": (250, 1500)}
IOT_ACTIVE = {"lit_hours": 4.0, "flow_m3": 1.0, "kwh": 1.0, "water_use_l": 50.0}
IOT_WINDOW_DAYS = 90
THRESHOLD = 2_500_000  # prototype sanction threshold used by split-work detection


@dataclass
class GenConfig:
    seed: int = 42
    n_base: int = 1400
    scale: float = 1.0          # multiplies counts of injected scenarios
    n_vendors: int = 60
    n_agencies: int = 25


def _h(s):
    return hashlib.sha256(s.encode()).hexdigest()


def _jitter(rng, lat, lng, km):
    ang, r = rng.uniform(0, 2 * np.pi), km * np.sqrt(rng.uniform())
    return lat + r * np.sin(ang) / 111.0, lng + r * np.cos(ang) / (111.0 * np.cos(np.radians(lat)))


def _name(cat, place, rng):
    noun = CATEGORIES[cat][0]
    return str(rng.choice([f"Construction of {noun} at {place}", f"{noun.capitalize()} works at {place}",
                           f"Providing {noun} in {place}"]))


def _desc(cat, qty, place, block, ward):
    noun, unit = CATEGORIES[cat][0], CATEGORIES[cat][1]
    return f"Construction of {qty:g} {unit} {noun} in {place}, ward {ward}, {block}"


def _make_work(rng, cfg, i, status=None):
    d = DISTRICTS[rng.integers(len(DISTRICTS))]
    cat = str(rng.choice(list(CATEGORIES)))
    noun, unit, med, sig, qlo, qhi, dlo, dhi = CATEGORIES[cat]
    hilly = rng.random() < d[5]
    qty = float(round(rng.uniform(qlo, qhi), 0))
    status = status or ("completed" if rng.random() < 0.65 else "ongoing")
    dur = int(rng.integers(dlo, dhi))
    if status == "completed":
        exp_c = AS_OF - pd.Timedelta(days=int(rng.integers(60, 1300)))
        start = exp_c - pd.Timedelta(days=dur)
    else:
        start = AS_OF - pd.Timedelta(days=int(rng.uniform(0.15, 0.9) * dur))
        exp_c = start + pd.Timedelta(days=dur)
    sanction = start - pd.Timedelta(days=int(rng.integers(15, 60)))
    rec = sanction - pd.Timedelta(days=int(rng.integers(30, 90)))
    years = (sanction - pd.Timestamp("2022-01-01")).days / 365
    uc = med * d[4] * (1.30 if hilly else 1.0) * (1.04 ** years) * rng.lognormal(0, sig)
    est = round(qty * uc, -2)
    sanc = round(est * rng.uniform(0.97, 1.03), -2)
    place = str(rng.choice(PLACES))
    lat, lng = _jitter(rng, d[2], d[3], RADIUS_KM)
    block, ward = f"{d[0]} Block {rng.integers(1, 5)}", int(rng.integers(1, 30))
    actual = None
    if status == "completed":
        actual = exp_c + pd.Timedelta(days=int(rng.uniform(-10, 0.15 * dur)))
        actual = min(actual, AS_OF - pd.Timedelta(days=5))
        prog = 100.0
    else:
        elapsed = (AS_OF - start).days / dur
        prog = float(np.clip(round(elapsed * rng.uniform(0.85, 1.05) * 100, 0), 2, 92))
    return {
        "work_id": f"W{i:05d}", "name": _name(cat, place, rng), "description": _desc(cat, qty, place, block, ward),
        "category": cat, "state": d[1], "district": d[0], "block": block, "ward": ward,
        "terrain": "hilly" if hilly else "plain", "latitude": lat, "longitude": lng,
        "agency": f"AG{rng.integers(1, cfg.n_agencies + 1):03d}",
        "vendor_id": f"V{rng.integers(1, cfg.n_vendors + 1):03d}",
        "estimated_amount": est, "sanctioned_amount": sanc, "quantity": qty, "unit": unit,
        "recommendation_date": rec, "sanction_date": sanction, "start_date": start,
        "expected_completion_date": exp_c, "actual_completion_date": actual, "physical_progress": prog,
        "completion_certificate": bool(status == "completed" and rng.random() < 0.9),
        "asset_info": {}, "_status": status, "_place": place, "_pay_mode": "normal",
        "_last_update": actual if status == "completed" else AS_OF - pd.Timedelta(days=int(rng.integers(3, 50))),
        "_dup_photo_of": None, "_no_evidence": False,
    }


def _payments(rng, w):
    sanc, prog = w["sanctioned_amount"], w["physical_progress"]
    rows, mode = [], w["_pay_mode"]
    start, last = w["start_date"], w["_last_update"]

    def add(amount, when, typ, rem=""):
        rows.append({"work_id": w["work_id"], "amount": round(float(amount), 0), "paid_on": when,
                     "payment_type": typ, "remarks": rem})
    span = max((last - start).days, 1)
    if mode == "gap":                       # money far ahead of progress, no documented advance
        total = sanc * rng.uniform(0.65, 0.9)
        for k in range(3):
            add(total / 3, start + pd.Timedelta(days=int(span * (k + 1) / 4)), "running_bill", "RA bill")
        return rows
    if mode == "advance_doc":               # documented procurement advance
        add(sanc * 0.4, start + pd.Timedelta(days=5), "advance", "material procurement advance")
        add(max(prog / 100 * sanc * 0.9, 0), start + pd.Timedelta(days=int(span * 0.6)), "milestone", "milestone 1")
        return rows
    adv = float(rng.choice([0, 0.1, 0.15])) if rng.random() < 0.5 else 0.0
    if adv:
        add(sanc * adv, start + pd.Timedelta(days=7), "advance", "mobilisation advance")
    target = max((prog / 100) * sanc * rng.uniform(0.9, 1.0) - adv * sanc, 0)
    n = 1 if prog < 25 else (2 if prog < 100 else 3)
    for k in range(n):
        typ = "final" if (prog >= 100 and k == n - 1) else "running_bill"
        add(target / n, start + pd.Timedelta(days=int(span * (k + 1) / (n + 0.5))), typ,
            "final bill" if typ == "final" else "RA bill")
    return [r for r in rows if r["amount"] > 0]


def _progress(rng, w):
    start, last, prog = w["start_date"], w["_last_update"], w["physical_progress"]
    n = int(np.clip((last - start).days // 35, 1, 12))
    rows = []
    for k in range(1, n + 1):
        when = start + (last - start) * (k / n)
        p = prog * (k / n) ** rng.uniform(0.9, 1.3)
        rows.append({"work_id": w["work_id"], "updated_on": when.normalize(),
                     "progress_pct": round(min(p, prog), 1), "remarks": ""})
    rows[-1]["progress_pct"] = prog
    return rows


def _evidence(rng, w, seed):
    if w["_no_evidence"]:
        return []
    n = 3 if w["_status"] == "completed" else 2
    rows = []
    for k in range(n):
        when = w["start_date"] + (w["_last_update"] - w["start_date"]) * rng.uniform(0.1, 1.0)
        lat, lng = w["latitude"], w["longitude"]
        if lat is None or pd.isna(lat):
            lat, lng = np.nan, np.nan
        elif lat <= 90:
            lat, lng = _jitter(rng, lat, lng, 0.03)
        rows.append({"work_id": w["work_id"], "type": "photo", "file_ref": f"evidence/{w['work_id']}_{k}.jpg",
                     "sha256": _h(f"{seed}-{w['work_id']}-{k}"), "image_key": _h(f"{seed}-{w['work_id']}-{k}"), "variant": 0, "captured_at": when,
                     "latitude": lat, "longitude": lng})
    return rows


def _variant_text(s, rng):
    for a, b in [("Construction of", "Const. of"), ("CC road", "C.C. Road"), ("works at", "work near"),
                 ("Providing", "Provision of")]:
        if rng.random() < 0.6:
            s = s.replace(a, b)
    return s


def generate(cfg: GenConfig | None = None):
    cfg = cfg or GenConfig()
    rng = np.random.default_rng(cfg.seed)
    rows = [_make_work(rng, cfg, i + 1) for i in range(cfg.n_base)]
    nid = cfg.n_base + 1
    truth = {}
    free = [int(x) for x in rng.permutation(cfg.n_base)]

    def take(pred=None):
        for k, idx in enumerate(free):
            if pred is None or pred(rows[idx]):
                return rows[free.pop(k)]
        raise RuntimeError("scenario pool exhausted")

    def sc(n):
        return max(1, int(round(n * cfg.scale)))

    def label(w, typ, anomaly, legit=False, group=None, note=""):
        truth[w["work_id"]] = dict(work_id=w["work_id"], scenario_type=typ, group_id=group,
                                   is_anomaly=anomaly, is_legit_unusual=legit, note=note)

    def new_row(**kw):
        nonlocal nid
        w = _make_work(rng, cfg, nid)
        nid += 1
        w.update(kw)
        return w

    def reset_timeline(w, ongoing_prog=30.0):
        w["start_date"] = AS_OF - pd.Timedelta(days=90)
        w["sanction_date"] = w["start_date"] - pd.Timedelta(days=30)
        w["recommendation_date"] = w["sanction_date"] - pd.Timedelta(days=40)
        w["expected_completion_date"] = AS_OF + pd.Timedelta(days=150)
        w["_status"] = "ongoing"
        w["actual_completion_date"] = None
        w["completion_certificate"] = False
        w["physical_progress"] = ongoing_prog
        w["_last_update"] = AS_OF - pd.Timedelta(days=int(rng.integers(5, 30)))

    ongoing = lambda w: w["_status"] == "ongoing"
    completed = lambda w: w["_status"] == "completed"

    # ---------------- ANOMALY SCENARIOS (is_anomaly=True) ----------------
    for _ in range(sc(40)):                       # contextual cost outliers
        w = take()
        f = float(rng.uniform(3.0, 5.0))
        w["estimated_amount"] = round(w["estimated_amount"] * f, -2)
        w["sanctioned_amount"] = round(w["sanctioned_amount"] * f, -2)
        label(w, "cost_outlier", True, note=f"unit cost x{f:.1f}")
    for _ in range(sc(40)):                       # payment far ahead of progress
        w = take(ongoing)
        w["physical_progress"] = float(rng.integers(10, 35))
        w["_pay_mode"] = "gap"
        label(w, "payment_gap", True)
    for _ in range(sc(40)):                       # stalled / badly delayed
        w = take(ongoing)
        dur = (w["expected_completion_date"] - w["start_date"]).days
        w["expected_completion_date"] = AS_OF - pd.Timedelta(days=int(rng.integers(180, 400)))
        w["start_date"] = w["expected_completion_date"] - pd.Timedelta(days=dur)
        w["sanction_date"] = w["start_date"] - pd.Timedelta(days=30)
        w["recommendation_date"] = w["sanction_date"] - pd.Timedelta(days=45)
        w["physical_progress"] = float(rng.integers(20, 60))
        w["_last_update"] = AS_OF - pd.Timedelta(days=int(rng.integers(130, 300)))
        label(w, "stalled_delay", True)
    for g in range(sc(25)):                       # duplicate candidates (original + near copy)
        o = take()
        lat, lng = _jitter(rng, o["latitude"], o["longitude"], 0.25)
        c = new_row(category=o["category"], state=o["state"], district=o["district"], block=o["block"],
                    ward=o["ward"], terrain=o["terrain"], latitude=lat, longitude=lng, unit=o["unit"],
                    agency=o["agency"], quantity=float(round(o["quantity"] * rng.uniform(0.98, 1.02))),
                    _place=o["_place"])
        c["name"] = _variant_text(o["name"], rng)
        c["description"] = _variant_text(o["description"], rng)
        f = float(rng.uniform(0.97, 1.03))
        c["estimated_amount"] = round(o["estimated_amount"] * f, -2)
        c["sanctioned_amount"] = round(o["sanctioned_amount"] * f, -2)
        shift = int(rng.integers(10, 60))
        if o["start_date"] + pd.Timedelta(days=shift) > AS_OF - pd.Timedelta(days=5):
            shift = max(0, (AS_OF - pd.Timedelta(days=5) - o["start_date"]).days)
        for k in ("recommendation_date", "sanction_date", "start_date", "expected_completion_date"):
            c[k] = o[k] + pd.Timedelta(days=shift)
        c["_status"] = o["_status"]
        c["actual_completion_date"] = None if o["actual_completion_date"] is None else min(o["actual_completion_date"] + pd.Timedelta(days=shift), AS_OF - pd.Timedelta(days=5))
        c["physical_progress"] = o["physical_progress"]
        c["completion_certificate"] = o["completion_certificate"]
        c["_last_update"] = c["actual_completion_date"] if c["_status"] == "completed" else min(o["_last_update"], AS_OF - pd.Timedelta(days=3))
        if c["_status"] == "completed" and c["actual_completion_date"] < c["start_date"]:
            c["actual_completion_date"] = c["start_date"] + pd.Timedelta(days=30); c["_last_update"] = c["actual_completion_date"]
        rows.append(c)
        label(o, "duplicate", True, group=f"DUP{g}", note="original of near-duplicate pair")
        label(c, "duplicate", True, group=f"DUP{g}", note="near-duplicate copy")
    for g in range(sc(8)):                        # split-work clusters, each just under the threshold
        d = DISTRICTS[rng.integers(len(DISTRICTS))]
        vendor = f"V{rng.integers(1, cfg.n_vendors + 1):03d}"
        base = pd.Timestamp("2025-03-01") + pd.Timedelta(days=int(rng.integers(0, 200)))
        place = str(rng.choice(PLACES))
        lat0, lng0 = _jitter(rng, d[2], d[3], RADIUS_KM)
        for k in range(int(rng.integers(3, 5))):
            lat, lng = _jitter(rng, lat0, lng0, 0.4)
            amt = round(THRESHOLD * float(rng.uniform(0.9, 0.99)), -2)
            qty = float(round(amt / (9000 * d[4])))
            san = base + pd.Timedelta(days=int(rng.integers(0, 40)))
            start = san + pd.Timedelta(days=30)
            exp_c = start + pd.Timedelta(days=150)
            el = max((AS_OF - start).days, 1) / 150
            w = new_row(category="Road", state=d[1], district=d[0], block=f"{d[0]} Block 1", terrain="plain",
                        latitude=lat, longitude=lng, vendor_id=vendor, unit="m", quantity=qty,
                        estimated_amount=amt, sanctioned_amount=amt, recommendation_date=san - pd.Timedelta(days=40),
                        sanction_date=san, start_date=start, expected_completion_date=exp_c,
                        _status="completed" if el > 1.05 else "ongoing", _place=place)
            w["name"] = f"CC road work at {place} main road (stretch {'ABCD'[k]})"
            w["description"] = f"Laying CC road at {place}, stretch {'ABCD'[k]}, {qty:g} m"
            if w["_status"] == "completed":
                w["actual_completion_date"] = exp_c + pd.Timedelta(days=5)
                w["physical_progress"] = 100.0
                w["_last_update"] = w["actual_completion_date"]
            else:
                w["actual_completion_date"] = None
                w["physical_progress"] = float(np.clip(round(el * 90), 5, 90))
                w["_last_update"] = AS_OF - pd.Timedelta(days=10)
            rows.append(w)
            label(w, "split_work", True, group=f"SPLIT{g}", note="part of a just-under-threshold cluster")
    for g in range(sc(12)):                       # repeated photographs across works
        a = take(completed)
        b = take(lambda x: x["_status"] == "completed" and x["category"] == a["category"])
        b["_dup_photo_of"] = a["work_id"]
        label(a, "repeated_photo", True, group=f"PHOTO{g}")
        label(b, "repeated_photo", True, group=f"PHOTO{g}")

    # ---------------- HARD NEGATIVES: legitimate unusual (is_anomaly=False) ----------------
    for g in range(sc(10)):                       # documented phased works (look like duplicates)
        o = take(completed)
        lat, lng = _jitter(rng, o["latitude"], o["longitude"], 0.3)
        c = new_row(category=o["category"], state=o["state"], district=o["district"], block=o["block"],
                    ward=o["ward"], terrain=o["terrain"], latitude=lat, longitude=lng, unit=o["unit"],
                    agency=o["agency"], quantity=o["quantity"], _place=o["_place"])
        c["name"] = o["name"] + " - Phase II"
        c["description"] = o["description"] + " (Phase II)"
        c["estimated_amount"], c["sanctioned_amount"] = o["estimated_amount"], o["sanctioned_amount"]
        reset_timeline(c, 30.0)
        o["asset_info"] = {"phase": "I", "phase_plan_ref": f"PP-{g}"}
        c["asset_info"] = {"phase": "II", "phase_plan_ref": f"PP-{g}"}
        rows.append(c)
        label(o, "phased_legit", False, True, f"PH{g}", "documented Phase I")
        label(c, "phased_legit", False, True, f"PH{g}", "documented Phase II")
    for _ in range(sc(10)):                       # special-specification expensive work, documented
        w = take()
        w["estimated_amount"] = round(w["estimated_amount"] * 2.3, -2)
        w["sanctioned_amount"] = round(w["sanctioned_amount"] * 2.3, -2)
        w["asset_info"] = {"special_specification": "High-altitude retaining structure with anchor bolts"}
        label(w, "special_spec_legit", False, True, note="documented special specification")
    for _ in range(sc(10)):                       # costly but NOT documented (system cannot know)
        w = take()
        w["estimated_amount"] = round(w["estimated_amount"] * 2.5, -2)
        w["sanctioned_amount"] = round(w["sanctioned_amount"] * 2.5, -2)
        label(w, "legit_undocumented", False, True, note="legit but undocumented; expected false positive")
    for _ in range(sc(10)):                       # documented procurement advance
        w = take(ongoing)
        w["physical_progress"] = float(rng.integers(10, 30))
        w["_pay_mode"] = "advance_doc"
        label(w, "advance_legit", False, True, note="documented procurement advance")
    for _ in range(sc(10)):                       # delay with documented cause
        w = take(ongoing)
        dur = (w["expected_completion_date"] - w["start_date"]).days
        w["expected_completion_date"] = AS_OF - pd.Timedelta(days=int(rng.integers(150, 300)))
        w["start_date"] = w["expected_completion_date"] - pd.Timedelta(days=dur)
        w["sanction_date"] = w["start_date"] - pd.Timedelta(days=30)
        w["recommendation_date"] = w["sanction_date"] - pd.Timedelta(days=45)
        w["physical_progress"] = float(rng.integers(30, 70))
        w["_last_update"] = AS_OF - pd.Timedelta(days=int(rng.integers(120, 200)))
        w["asset_info"] = {"delay_reason": "Court stay order", "delay_ref": "WP-2025-118"}
        label(w, "documented_delay_legit", False, True, note="documented court stay")

    # ---------------- MISSING DATA & DATA ERRORS (not anomalies) ----------------
    for idx in free:
        w = rows[idx]
        if rng.random() < 0.03: w["quantity"] = None
        if rng.random() < 0.03: w["latitude"], w["longitude"] = None, None
        if rng.random() < 0.02: w["vendor_id"] = None
        if rng.random() < 0.03: w["_no_evidence"] = True
    for et, n in [("progress_gt_100", 8), ("bad_latitude", 6), ("payment_mismatch", 6), ("completion_before_start", 5)]:
        for _ in range(sc(n)):
            w = take(lambda x: x["latitude"] is not None and x["quantity"] is not None)
            if et == "progress_gt_100":
                w["physical_progress"] = float(rng.integers(105, 140))
            elif et == "bad_latitude":
                w["latitude"] = float(rng.uniform(95, 140))
            elif et == "payment_mismatch":
                w["_exp_mismatch"] = True
            else:
                w["actual_completion_date"] = w["start_date"] - pd.Timedelta(days=20)
                w["_status"] = "completed"
                w["physical_progress"] = 100.0
            label(w, "data_error", False, note=et)
    rng2 = np.random.default_rng(cfg.seed + 1000)   # independent stream for the evidence-location scenario
    gps_cands = [i for i in free if not rows[i]["_no_evidence"] and rows[i]["latitude"] is not None and rows[i]["_status"] == "completed"
                 and rows[i]["work_id"] not in truth]
    for i in rng2.choice(gps_cands, size=min(sc(8), len(gps_cands)), replace=False):
        w = rows[int(i)]; w["_gps_far"] = True
        label(w, "photo_location_mismatch", True, note="evidence photo geotag far from site")
    for w in rows:
        if w["work_id"] not in truth:
            truth[w["work_id"]] = dict(work_id=w["work_id"], scenario_type="normal", group_id=None,
                                       is_anomaly=False, is_legit_unusual=False, note="")

    # ---------------- child tables ----------------
    pays, progs, evs = [], [], []
    for w in rows:
        p = _payments(rng, w)
        pays += p
        progs += _progress(rng, w)
        evs += _evidence(rng, w, cfg.seed)
    ev_df = pd.DataFrame(evs)
    for w in rows:                                # inject repeated photograph hashes
        if w["_dup_photo_of"]:
            src = ev_df[ev_df.work_id == w["_dup_photo_of"]]
            m = ev_df[ev_df.work_id == w["work_id"]]
            if len(src) and len(m):
                ev_df.loc[m.index[0], "sha256"] = src.iloc[0]["sha256"]
                ev_df.loc[m.index[0], "image_key"] = src.iloc[0]["image_key"]
    far = {w["work_id"] for w in rows if w.get("_gps_far")}
    for wid in far:                                # geotag of first photo moved 6-30 km away
        m = ev_df[ev_df.work_id == wid]
        if len(m):
            i0 = m.index[0]; ang = rng2.uniform(0, 2 * np.pi); km = rng2.uniform(6, 30)
            ev_df.loc[i0, "latitude"] += km * np.sin(ang) / 111.0; ev_df.loc[i0, "longitude"] += km * np.cos(ang) / 111.0
    for w in rows:                                 # half of reused photos are edited copies (different file hash, similar picture)
        if w["_dup_photo_of"]:
            m = ev_df[ev_df.work_id == w["work_id"]]; src = ev_df[ev_df.work_id == w["_dup_photo_of"]]
            if len(m) and len(src) and rng2.random() < 0.5:
                ev_df.loc[m.index[0], "sha256"] = _h(f"{cfg.seed}-edited-{w['work_id']}"); ev_df.loc[m.index[0], "variant"] = 1
                truth[w["work_id"]]["note"] = "edited copy of another work's photo (different file hash)"
            elif len(m):
                truth[w["work_id"]]["note"] = "byte-identical photo reused from another work"
    cat_of = {w["work_id"]: w["category"] for w in rows}
    cache = {}
    def _ph(r):
        k = (r.image_key, cat_of[r.work_id], int(r.variant))
        if k not in cache: cache[k] = phash_of(*k)
        return cache[k]
    if len(ev_df): ev_df["phash"] = [_ph(r) for r in ev_df.itertuples()]
    pay_df = pd.DataFrame(pays)
    exp = pay_df.groupby("work_id")["amount"].sum()
    out = []
    for w in rows:
        r = {k: v for k, v in w.items() if not k.startswith("_")}
        r["expenditure"] = float(exp.get(w["work_id"], 0.0)) * (1.4 if w.get("_exp_mismatch") else 1.0)
        r["asset_info"] = json.dumps(r["asset_info"]) if r["asset_info"] else ""
        out.append(r)
    cols = ["work_id", "name", "description", "category", "state", "district", "block", "ward", "terrain",
            "latitude", "longitude", "agency", "vendor_id", "estimated_amount", "sanctioned_amount", "expenditure",
            "quantity", "unit", "recommendation_date", "sanction_date", "start_date", "expected_completion_date",
            "actual_completion_date", "physical_progress", "completion_certificate", "asset_info"]
    works = pd.DataFrame(out)[cols]
    districts = pd.DataFrame([dict(district=d[0], state=d[1], latitude=d[2], longitude=d[3],
                                   radius_km=DISTRICT_CHECK_KM) for d in DISTRICTS])
    devices, readings = _iot(cfg, rows, truth, sc)
    return dict(works=works, payments=pay_df, progress_updates=pd.DataFrame(progs), evidence=ev_df,
                districts=districts, devices=devices, readings=readings, ground_truth=pd.DataFrame(list(truth.values())))


def _iot(cfg, rows, truth, sc):
    """Simulated monitoring devices + 90 days of daily readings for some completed works (independent RNG stream)."""
    rng3 = np.random.default_rng(cfg.seed + 2000)
    elig = [w for w in rows if truth[w["work_id"]]["scenario_type"] == "normal" and w["category"] in IOT and w["actual_completion_date"] is not None
            and w["physical_progress"] == 100.0 and w["latitude"] is not None]
    order = [elig[i] for i in rng3.permutation(len(elig))]
    chosen = order[: int(len(order) * 0.6)]
    old = [w for w in chosen if w["actual_completion_date"] <= AS_OF - pd.Timedelta(days=120)]
    scen = {}
    def pick(kind, n):
        for _ in range(min(sc(n), len(old))):
            w = old.pop(); scen[w["work_id"]] = kind
    pick("iot_inactive", 14); pick("iot_location_mismatch", 6); pick("iot_maintenance_legit", 8); pick("iot_connectivity_legit", 8)
    dev_rows, rd_rows = [], []
    days = pd.date_range(AS_OF - pd.Timedelta(days=IOT_WINDOW_DAYS - 1), AS_OF)
    for k, w in enumerate(chosen, start=1):
        typ, metric, unit = IOT[w["category"]]; kind = scen.get(w["work_id"], "normal")
        lat, lng = _jitter(rng3, w["latitude"], w["longitude"], 0.02)
        if kind == "iot_location_mismatch":
            ang, km = rng3.uniform(0, 2 * np.pi), rng3.uniform(5, 40)
            lat, lng = w["latitude"] + km * np.sin(ang) / 111.0, w["longitude"] + km * np.cos(ang) / 111.0
        did = f"D{k:04d}"; status, note = "active", ""
        if kind == "iot_maintenance_legit": status, note = "maintenance", f"Scheduled maintenance ref MNT-{k:04d}"
        dev_rows.append({"device_id": did, "work_id": w["work_id"], "device_type": typ, "metric": metric, "unit": unit,
                         "installed_on": w["actual_completion_date"] + pd.Timedelta(days=3), "status": status, "status_note": note,
                         "latitude": lat, "longitude": lng})
        lo, hi = IOT_TYPICAL[metric]; thr = IOT_ACTIVE[metric]
        for i, d in enumerate(days):
            if d < w["actual_completion_date"] + pd.Timedelta(days=3): continue
            from_end = len(days) - i
            miss_p = {"iot_connectivity_legit": 0.62}.get(kind, 0.02)
            if rng3.random() < miss_p: continue
            dead = kind == "iot_inactive" or (kind == "iot_maintenance_legit" and from_end <= 35)
            if dead: v = float(rng3.uniform(0, 0.05) * thr)
            elif rng3.random() < 0.02: v = 0.0
            else: v = float(rng3.uniform(lo, hi))
            rd_rows.append({"device_id": did, "date": d.date().isoformat(), "value": round(v, 2)})
    for w in rows:
        kind = scen.get(w["work_id"])
        if kind:
            anomaly = kind in ("iot_inactive", "iot_location_mismatch")
            truth[w["work_id"]] = dict(work_id=w["work_id"], scenario_type=kind, group_id=None, is_anomaly=anomaly, is_legit_unusual=not anomaly,
                                       note={"iot_inactive": "device shows no activity on a work reported complete", "iot_location_mismatch": "device registered far from site",
                                             "iot_maintenance_legit": "documented maintenance", "iot_connectivity_legit": "patchy connectivity, normal activity"}[kind])
    return pd.DataFrame(dev_rows), pd.DataFrame(rd_rows)


def write(frames, out):
    os.makedirs(out, exist_ok=True)
    for k, df in frames.items():
        df.to_csv(os.path.join(out, f"{k}.csv"), index=False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--out", default="simulation/data/seed42")
    a = ap.parse_args()
    fr = generate(GenConfig(seed=a.seed, scale=a.scale))
    write(fr, a.out)
    print(len(fr["works"]), "works written to", a.out)
    print(fr["ground_truth"].scenario_type.value_counts().to_string())
