from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from ..core.db import get_db
from ..core.security import current_user
from .. import models as m
from ..services.access import district_filter, can_view_work
from ..services.workflow import TRANSITIONS
from ..services import evidence as evsvc

router = APIRouter(prefix="/api/works", tags=["works"])

def latest_run_id(db):
    return db.execute(select(func.max(m.DetectionRun.id))).scalar()

@router.get("")
def list_works(q: str | None = None, district: str | None = None, category: str | None = None, page: int = 1, page_size: int = 25,
               u=Depends(current_user), db: Session = Depends(get_db)):
    st = district_filter(select(m.Work), u)
    if district: st = st.where(m.Work.district == district)
    if category: st = st.where(m.Work.category == category)
    if q: st = st.where(or_(m.Work.name.ilike(f"%{q}%"), m.Work.work_id.ilike(f"%{q}%")))
    total = db.execute(select(func.count()).select_from(st.subquery())).scalar()
    rows = db.execute(st.order_by(m.Work.work_id).offset((page - 1) * page_size).limit(min(page_size, 100))).scalars().all()
    return {"total": total, "items": [{"work_id": w.work_id, "name": w.name, "district": w.district, "category": w.category,
                                       "sanctioned_amount": w.sanctioned_amount, "expenditure": w.expenditure, "progress": w.physical_progress} for w in rows]}

@router.get("/{work_id}")
def work_detail(work_id: str, u=Depends(current_user), db: Session = Depends(get_db)):
    w = db.get(m.Work, work_id)
    if not w or not can_view_work(u, w): raise HTTPException(404, "Work not found")   # 404 avoids leaking out-of-scope IDs
    d = {c.name: getattr(w, c.name) for c in w.__table__.columns}
    rid = latest_run_id(db); engines, assess = [], None
    if rid:
        engines = [{"engine": e.engine, "applicable": e.applicable, "severity": e.severity, "confidence": e.confidence, "reasons": e.reasons,
                    "evidence": e.evidence, "comparison_group": e.comparison_group}
                   for e in db.execute(select(m.EngineResult).where(m.EngineResult.run_id == rid, m.EngineResult.work_id == work_id)).scalars()]
        a = db.execute(select(m.RiskAssessment).where(m.RiskAssessment.run_id == rid, m.RiskAssessment.work_id == work_id)).scalar_one_or_none()
        if a: assess = {"score": a.score, "band": a.band, "alert": a.alert, "coverage": a.coverage, "reliability": a.reliability, "contributions": a.contributions,
                        "reasons": a.reasons, "not_evaluable": a.not_evaluable, "run_id": rid}
    cost = next((e for e in engines if e["engine"] == "cost" and e["comparison_group"]), None)
    peers = []
    if cost:
        g = cost["comparison_group"]; st = select(m.Work).where(m.Work.category == w.category, m.Work.unit == w.unit, m.Work.work_id != work_id, m.Work.quantity > 0)
        if "district" in g["by"]: st = st.where(m.Work.district == w.district)
        elif "state" in g["by"]: st = st.where(m.Work.state == w.state)
        if "terrain" in g["by"]: st = st.where(m.Work.terrain == w.terrain)
        peers = [{"work_id": p.work_id, "name": p.name, "cost_per_unit": round(p.sanctioned_amount / p.quantity, 1), "district": p.district} for p in db.execute(st.limit(8)).scalars()]
    pairs = [p for e in engines if e["engine"] == "duplicate" for p in e["evidence"].get("pairs", [])]
    partner_ids = {x for p in pairs for x in p["pair"]} - {work_id}
    partners = {p.work_id: {"work_id": p.work_id, "name": p.name, "description": p.description, "category": p.category, "latitude": p.latitude, "longitude": p.longitude,
                            "sanctioned_amount": p.sanctioned_amount, "sanction_date": p.sanction_date, "quantity": p.quantity, "unit": p.unit}
                for p in db.execute(select(m.Work).where(m.Work.work_id.in_(partner_ids))).scalars()} if partner_ids else {}
    devs = []
    for dv in db.execute(select(m.Device).where(m.Device.work_id == work_id)).scalars():
        series = db.execute(select(m.SensorReading.reading_date, m.SensorReading.value).where(m.SensorReading.device_id == dv.device_id)
                            .order_by(m.SensorReading.reading_date.desc()).limit(60)).all()
        devs.append({"device_id": dv.device_id, "type": dv.device_type, "metric": dv.metric, "unit": dv.unit, "status": dv.status, "status_note": dv.status_note,
                     "installed_on": dv.installed_on, "series": [{"d": str(d), "v": v} for d, v in reversed(series)]})
    dq = db.get(m.DataQuality, work_id)
    cases = [{"id": c.id, "status": c.status, "created_at": c.created_at} for c in db.execute(select(m.Case).where(m.Case.work_id == work_id).order_by(m.Case.id.desc())).scalars()]
    return {"work": d, "assessment": assess, "engines": engines, "peers": peers, "duplicate_partners": partners, "devices": devs, "cases": cases,
            "data_quality": None if not dq else {"score": dq.dq_score, "completeness": dq.completeness, "validity": dq.validity},
            "dq_issues": [{"rule": i.rule_code, "severity": i.severity, "message": i.message} for i in db.execute(select(m.ValidationIssue).where(m.ValidationIssue.work_id == work_id)).scalars()],
            "payments": [{"amount": p.amount, "paid_on": p.paid_on, "type": p.payment_type, "remarks": p.remarks} for p in db.execute(select(m.Payment).where(m.Payment.work_id == work_id).order_by(m.Payment.paid_on)).scalars()],
            "progress": [{"on": p.updated_on, "pct": p.progress_pct} for p in db.execute(select(m.ProgressUpdate).where(m.ProgressUpdate.work_id == work_id).order_by(m.ProgressUpdate.updated_on)).scalars()],
            "evidence": evsvc.items_for_work(db, u, w),
            "disclaimer": "Risk scores indicate review priority only. They are not probabilities of fraud or findings of wrongdoing."}
