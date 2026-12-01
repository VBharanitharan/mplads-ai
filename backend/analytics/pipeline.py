"""Orchestrates validation -> features -> engines -> aggregation. Framework-independent (no web/db imports)."""
from __future__ import annotations
import hashlib
import pandas as pd
from .common import get_config, parse_dates
from .validation import validate, clean_for_engines
from .features import build_features
from .aggregation import aggregate
from .engines import cost, payment, delay, duplicate, iot, evidence as evidence_engine

def data_checksum(works: pd.DataFrame) -> str:
    return hashlib.sha256(pd.util.hash_pandas_object(works.astype(str), index=False).values.tobytes()).hexdigest()[:16]

def run_pipeline(works, payments, progress, evidence, districts=None, cfg=None, as_of="2026-03-31", devices=None, readings=None):
    cfg = cfg or get_config(); as_of = pd.Timestamp(as_of)
    works = works.copy()
    issues, dq, dq_summary = validate(works, payments, evidence, districts, as_of)
    clean = clean_for_engines(works)
    f = build_features(clean, payments, progress, evidence, as_of)
    res = (cost.run(f, cfg) + payment.run(f, cfg) + delay.run(f, cfg, as_of) + duplicate.run(f, cfg)
           + evidence_engine.run(f, evidence, cfg) + iot.run(f, devices, readings, cfg, as_of))
    er = pd.DataFrame(res)
    assess = aggregate(er, cfg)
    return {"issues": issues, "dq": dq, "dq_summary": dq_summary, "features": f, "engine_results": er,
            "assessments": assess, "config": cfg, "checksum": data_checksum(works)}
