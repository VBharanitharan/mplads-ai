import json, subprocess
import pandas as pd
from sqlalchemy import select, insert, update
from sqlalchemy.orm import Session
from .. import models as m
from ..core.config import settings
from . import audit, ingest
from analytics.common import get_config
from analytics.pipeline import run_pipeline

CODE_VERSION = "mvp-0.1"

def active_config(db: Session) -> m.ModelConfig:
    c = db.execute(select(m.ModelConfig).where(m.ModelConfig.active == True).order_by(m.ModelConfig.id.desc())).scalars().first()  # noqa: E712
    if not c:
        cfg = get_config(); c = m.ModelConfig(version=cfg["version"], config=cfg, active=True); db.add(c); db.flush()
    return c

def _df_records(df, cols):
    out = []
    for r in df[cols].to_dict("records"):
        out.append({k: (None if (isinstance(v, float) and pd.isna(v)) else v) for k, v in r.items()})
    return out

def run_detection(db: Session, user) -> dict:
    fr = ingest.load_frames(db)
    if fr["works"].empty: return {"error": "No data loaded"}
    mc = active_config(db); cfg = get_config(mc.config)
    res = run_pipeline(fr["works"], fr["payments"], fr["progress_updates"], fr["evidence"],
                       fr["districts"] if len(fr["districts"]) else None, cfg, settings.AS_OF,
                       devices=fr["devices"], readings=fr["readings"])
    run = m.DetectionRun(config_id=mc.id, config_snapshot=cfg, data_checksum=res["checksum"], code_version=CODE_VERSION,
                         n_works=len(fr["works"]), triggered_by=user.id if user else None)
    db.add(run); db.flush()
    er = res["engine_results"].copy(); er["run_id"] = run.id
    db.execute(insert(m.EngineResult), _df_records(er, ["run_id", "work_id", "engine", "applicable", "severity", "confidence", "reasons", "evidence", "comparison_group"]))
    dq = res["dq"].set_index("work_id")["dq_score"]
    a = res["assessments"].copy(); a["run_id"] = run.id; a["data_quality_at_time"] = a["work_id"].map(dq)
    db.execute(insert(m.RiskAssessment), _df_records(a, ["run_id", "work_id", "score", "band", "alert", "coverage", "reliability", "contributions", "reasons", "not_evaluable", "data_quality_at_time"]))
    db.flush()
    ids = {x.work_id: x.id for x in db.execute(select(m.RiskAssessment).where(m.RiskAssessment.run_id == run.id)).scalars()}
    open_cases = {c.work_id for c in db.execute(select(m.Case).where(m.Case.status != "closed")).scalars()}
    actor = user.email if user else "system"; created = 0
    for _, r in a[a["alert"]].iterrows():
        if r.work_id in open_cases: continue
        snap = {"run_id": run.id, "score": r.score, "band": r.band, "coverage": r.coverage, "reliability": None if pd.isna(r.reliability) else r.reliability,
                "contributions": r.contributions, "reasons": r.reasons, "data_quality": None if pd.isna(r.data_quality_at_time) else float(r.data_quality_at_time),
                "config_version": cfg["version"], "data_checksum": res["checksum"]}
        c = m.Case(work_id=r.work_id, assessment_id=ids[r.work_id], alert_snapshot=json.loads(json.dumps(snap, default=str)), status="pending_assignment")
        db.add(c); db.flush(); created += 1
        audit.log(db, actor, "alert_created", "case", c.id, {"work_id": r.work_id, "score": r.score, "band": r.band, "reasons": r.reasons,
                                                              "run_id": run.id, "config_version": cfg["version"], "data_checksum": res["checksum"]})
    audit.log(db, actor, "detection_run", "run", run.id, {"works": len(fr["works"]), "alerts": int(a.alert.sum()), "new_cases": created})
    return {"run_id": run.id, "works": len(fr["works"]), "alerts": int(a.alert.sum()), "new_cases": created,
            "band_counts": a.band.value_counts().to_dict(), "data_checksum": res["checksum"]}
