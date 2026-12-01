"""Shared helpers and the default (prototype) configuration."""
from __future__ import annotations
import copy, json
import numpy as np
import pandas as pd

DATE_COLS = ["recommendation_date", "sanction_date", "start_date", "expected_completion_date", "actual_completion_date"]

DEFAULT_CONFIG = {
    "version": "proto-0.1",
    "note": "Prototype weights/thresholds. NOT official MPLADS thresholds; not validated fraud-risk categories.",
    "weights": {"cost": 22, "duplicate": 22, "payment": 18, "delay": 13, "vendor": 8, "evidence": 7, "iot": 10},   # sums to 100; rebalanced to add the IoT signal
    "severity_floor": 0.15,          # engine severities below this contribute nothing
    "correlation_discount": 0.25,    # discount on weaker signals inside a correlated group
    "correlated_groups": [["payment", "delay"], ["cost", "duplicate"]],
    "bands": {"low": [0, 30], "medium": [31, 60], "high": [61, 80], "critical": [81, 100]},
    "engine_flag_threshold": 0.30,   # used by evaluation to turn severity into a per-engine flag
    "cost": {"min_group": 8, "z_start": 2.5, "z_full": 5.0, "special_spec_damping": 0.5},
    "payment": {"tolerance": 0.10, "plain_advance_cap": 0.20, "procurement_advance_cap": 0.50, "excess_full": 0.40},
    "delay": {"ratio_start": 0.25, "ratio_full": 1.0, "stale_start_days": 90, "stale_full_days": 270,
              "documented_cause_damping": 0.4},
    "duplicate": {"radius_km": 1.5, "pair_score": 0.75, "min_text": 0.55, "min_cost_sim": 0.80, "window_days": 120,
                  "threshold_amount": 2_500_000, "split_band": 0.85, "split_window_days": 90,
                  "phase_damping": 0.3, "use_embeddings": False,
                  "weights": {"text": 0.35, "geo": 0.25, "cost": 0.20, "time": 0.10, "qty": 0.10}},
    "iot": {"window_days": 30, "min_days": 10, "min_reports": 5, "max_km": 1.0, "documented_damping": 0.25,
            "active_threshold": {"lit_hours": 4.0, "flow_m3": 1.0, "kwh": 1.0, "water_use_l": 50.0}},
    "evidence": {"pre_start_slack_days": 30, "phash_max_distance": 28, "max_gps_km": 1.0},   # 28 of 256 bits
}

def get_config(overrides: dict | None = None) -> dict:
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    def merge(a, b):
        for k, v in b.items():
            if isinstance(v, dict) and isinstance(a.get(k), dict): merge(a[k], v)
            else: a[k] = v
    if overrides: merge(cfg, overrides)
    return cfg

def haversine_km(lat1, lng1, lat2, lng2):
    p = np.pi / 180
    a = np.sin((lat2 - lat1) * p / 2) ** 2 + np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lng2 - lng1) * p / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(a))

def parse_dates(df: pd.DataFrame, cols=DATE_COLS) -> pd.DataFrame:
    df = df.copy()
    for c in cols:
        if c in df: df[c] = pd.to_datetime(df[c], errors="coerce")
    return df

def parse_asset_info(v) -> dict:
    if isinstance(v, dict): return v
    if v is None or (isinstance(v, float) and np.isnan(v)) or v == "": return {}
    try:
        r = json.loads(v); return r if isinstance(r, dict) else {}
    except Exception:
        return {}

def result(work_id, engine, applicable, severity=0.0, confidence=0.0, reasons=None, evidence=None, group=None):
    return {"work_id": work_id, "engine": engine, "applicable": bool(applicable), "severity": float(severity),
            "confidence": float(confidence), "reasons": reasons or [], "evidence": evidence or {}, "comparison_group": group}

def clip01(x): return float(min(max(x, 0.0), 1.0))
