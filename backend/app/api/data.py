import sys, pathlib
import pandas as pd
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy import select, func, delete
from sqlalchemy.orm import Session
from ..core.config import settings
from ..core.db import get_db
from ..core.security import require_roles, current_user
from .. import models as m
from ..services import ingest, audit
from ..services.access import district_filter

router = APIRouter(prefix="/api", tags=["data"])
admin = require_roles("central_admin")

@router.post("/datasets/upload")
async def upload(works: UploadFile = File(...), payments: UploadFile | None = File(None), progress_updates: UploadFile | None = File(None),
                 evidence: UploadFile | None = File(None), districts: UploadFile | None = File(None),
                 devices: UploadFile | None = File(None), readings: UploadFile | None = File(None),
                 u=Depends(admin), db: Session = Depends(get_db)):
    frames = {"works": ingest.read_table(await works.read(), works.filename, settings.MAX_UPLOAD_MB)}
    for key, f in (("payments", payments), ("progress_updates", progress_updates), ("evidence", evidence), ("districts", districts), ("devices", devices), ("readings", readings)):
        if f is not None: frames[key] = ingest.read_table(await f.read(), f.filename, settings.MAX_UPLOAD_MB)
    r = ingest.ingest(db, frames, works.filename, "upload", u.id, settings.AS_OF)
    audit.log(db, u.email, "dataset_uploaded", "upload", r["upload_id"], {"file": works.filename, "rows": r["rows"]}); db.commit()
    return r

@router.post("/datasets/load-simulated")
def load_simulated(seed: int = 42, u=Depends(admin), db: Session = Depends(get_db)):
    """Loads SYNTHETIC data (clearly labelled). Not eSAKSHI data."""
    root = pathlib.Path(__file__).resolve().parents[3]
    if str(root) not in sys.path: sys.path.insert(0, str(root))
    try: from simulation.generate import generate, GenConfig
    except ImportError as e: raise HTTPException(500, f"simulation package could not be imported: {e}")
    fr = generate(GenConfig(seed=seed))
    r = ingest.ingest(db, fr, f"simulated_seed{seed}", "simulated", u.id, settings.AS_OF)
    db.execute(delete(m.SimGroundTruth))
    gt = fr["ground_truth"].where(fr["ground_truth"].notna(), None)
    db.add_all([m.SimGroundTruth(work_id=x["work_id"], scenario_type=x["scenario_type"], group_id=x["group_id"], is_anomaly=bool(x["is_anomaly"]),
                                 is_legit_unusual=bool(x["is_legit_unusual"]), note=x["note"]) for x in gt.to_dict("records")])
    audit.log(db, u.email, "simulated_data_loaded", "upload", r["upload_id"], {"seed": seed, "rows": r["rows"]}); db.commit()
    return r | {"label": "SIMULATED DATA"}

@router.get("/datasets/uploads")
def uploads(u=Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": x.id, "filename": x.filename, "source": x.source, "rows": x.row_count, "created_at": x.created_at} for x in
            db.execute(select(m.DatasetUpload).order_by(m.DatasetUpload.id.desc()).limit(20)).scalars()]

@router.get("/data-quality/summary")
def dq_summary(u=Depends(current_user), db: Session = Depends(get_db)):
    up = db.execute(select(m.DatasetUpload).order_by(m.DatasetUpload.id.desc())).scalars().first()
    if not up: return {"loaded": False}
    q = select(m.DataQuality.dq_score).join(m.Work, m.Work.work_id == m.DataQuality.work_id); q = district_filter(q, u)
    scores = [r for r in db.execute(q).scalars()]
    bins = {"<60": 0, "60-80": 0, "80-95": 0, ">=95": 0}
    for s in scores: bins["<60" if s < 60 else "60-80" if s < 80 else "80-95" if s < 95 else ">=95"] += 1
    return {"loaded": True, "source": up.source, "upload_id": up.id, "summary": up.summary, "dq_distribution": bins,
            "note": "Data quality is reported separately from risk and never raises a risk score."}

@router.get("/data-quality/issues")
def dq_issues(work_id: str | None = None, rule_code: str | None = None, severity: str | None = None, page: int = 1, page_size: int = 50,
              u=Depends(current_user), db: Session = Depends(get_db)):
    q = select(m.ValidationIssue).join(m.Work, m.Work.work_id == m.ValidationIssue.work_id); q = district_filter(q, u)
    for col, v in ((m.ValidationIssue.work_id, work_id), (m.ValidationIssue.rule_code, rule_code), (m.ValidationIssue.severity, severity)):
        if v: q = q.where(col == v)
    total = db.execute(select(func.count()).select_from(q.subquery())).scalar()
    rows = db.execute(q.order_by(m.ValidationIssue.id).offset((page - 1) * page_size).limit(min(page_size, 200))).scalars()
    return {"total": total, "items": [{"work_id": r.work_id, "field": r.field, "rule": r.rule_code, "severity": r.severity, "message": r.message} for r in rows]}
