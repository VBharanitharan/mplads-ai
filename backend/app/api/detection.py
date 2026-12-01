import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..core.db import get_db
from ..core.security import require_roles
from .. import models as m
from ..services import detection as svc, audit
from analytics.common import get_config
from analytics.evaluation import evaluate

router = APIRouter(prefix="/api", tags=["detection"])
admin = require_roles("central_admin"); viewer = require_roles("central_admin", "auditor")

@router.post("/detection/run")
def run(u=Depends(admin), db: Session = Depends(get_db)):
    r = svc.run_detection(db, u); db.commit()
    if "error" in r: raise HTTPException(400, r["error"])
    return r

@router.get("/detection/runs")
def runs(u=Depends(viewer), db: Session = Depends(get_db)):
    return [{"id": r.id, "started_at": r.started_at, "n_works": r.n_works, "config_version": r.config_snapshot.get("version"),
             "data_checksum": r.data_checksum, "code_version": r.code_version} for r in db.execute(select(m.DetectionRun).order_by(m.DetectionRun.id.desc()).limit(20)).scalars()]

@router.get("/detection/config")
def get_cfg(u=Depends(viewer), db: Session = Depends(get_db)):
    c = svc.active_config(db); db.commit(); return {"id": c.id, "config": c.config}

class ConfigUpdate(BaseModel):
    weights: dict[str, float] | None = None
    severity_floor: float | None = Field(None, ge=0, le=1)
    correlation_discount: float | None = Field(None, ge=0, le=1)

@router.put("/detection/config")
def put_cfg(b: ConfigUpdate, u=Depends(admin), db: Session = Depends(get_db)):
    cur = svc.active_config(db); cfg = get_config(cur.config)
    if b.weights:
        if set(b.weights) - set(cfg["weights"]) or any(v < 0 for v in b.weights.values()): raise HTTPException(422, "Unknown engine or negative weight")
        if sum({**cfg["weights"], **b.weights}.values()) > 100.0001: raise HTTPException(422, "Weights must sum to at most 100")
        cfg["weights"].update(b.weights)
    if b.severity_floor is not None: cfg["severity_floor"] = b.severity_floor
    if b.correlation_discount is not None: cfg["correlation_discount"] = b.correlation_discount
    cfg["version"] = f"custom-{cur.id + 1}"; cur.active = False
    new = m.ModelConfig(version=cfg["version"], config=cfg, active=True); db.add(new); db.flush()
    audit.log(db, u.email, "config_changed", "model_config", new.id, {"changes": b.model_dump(exclude_none=True)}); db.commit()
    return {"id": new.id, "config": cfg}

@router.get("/evaluation/latest")
def evaluation(u=Depends(viewer), db: Session = Depends(get_db)):
    run = db.execute(select(m.DetectionRun).order_by(m.DetectionRun.id.desc())).scalars().first()
    if not run: raise HTTPException(404, "No detection run yet")
    truth = pd.DataFrame([{c.name: getattr(t, c.name) for c in t.__table__.columns} for t in db.execute(select(m.SimGroundTruth)).scalars()])
    if truth.empty: raise HTTPException(404, "No simulated ground truth loaded (evaluation applies to simulated data only)")
    er = pd.DataFrame([{"work_id": e.work_id, "engine": e.engine, "applicable": e.applicable, "severity": e.severity}
                       for e in db.execute(select(m.EngineResult).where(m.EngineResult.run_id == run.id)).scalars()])
    a = pd.DataFrame([{"work_id": r.work_id, "score": r.score, "band": r.band, "alert": r.alert}
                      for r in db.execute(select(m.RiskAssessment).where(m.RiskAssessment.run_id == run.id)).scalars()])
    res = evaluate(a, er, truth, run.config_snapshot)
    db.add(m.EvaluationResult(run_id=run.id, dataset_label="synthetic", result=res)); db.commit()
    return {"run_id": run.id, **res}
