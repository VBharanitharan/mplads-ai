import datetime as dt
import pandas as pd
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..core.config import settings
from ..core.db import get_db
from ..core.security import current_user, require_roles
from .. import models as m
from ..services import audit
from ..services.access import district_filter
from .works import latest_run_id

router = APIRouter(prefix="/api", tags=["dashboard"])

@router.get("/dashboard/metrics")
def metrics(district: str | None = None, u=Depends(current_user), db: Session = Depends(get_db)):
    st = district_filter(select(m.Work), u)
    if district: st = st.where(m.Work.district == district)
    rows = db.execute(st).scalars().all()
    if not rows: return {"loaded": False}
    as_of = dt.date.fromisoformat(settings.AS_OF)
    done = lambda w: w.actual_completion_date is not None or (w.physical_progress or 0) >= 100
    delayed = lambda w: (w.expected_completion_date and ((w.actual_completion_date and w.actual_completion_date > w.expected_completion_date) or (not done(w) and w.expected_completion_date < as_of)))
    ids = {w.work_id for w in rows}
    by_cat, by_dist = {}, {}
    for w in rows:
        by_cat.setdefault(w.category or "Unknown", [0, 0.0]); by_cat[w.category or "Unknown"][0] += 1; by_cat[w.category or "Unknown"][1] += w.sanctioned_amount or 0
        by_dist.setdefault(w.district or "Unknown", [0, 0.0, 0.0]); x = by_dist[w.district or "Unknown"]; x[0] += 1; x[1] += w.sanctioned_amount or 0; x[2] += w.expenditure or 0
    rid = latest_run_id(db); risk = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    if rid:
        for b, n in db.execute(select(m.RiskAssessment.band, func.count()).where(m.RiskAssessment.run_id == rid, m.RiskAssessment.work_id.in_(ids)).group_by(m.RiskAssessment.band)).all(): risk[b] = n
    cq = district_filter(select(m.Case.status, func.count()).join(m.Work, m.Work.work_id == m.Case.work_id), u)
    if district: cq = cq.where(m.Work.district == district)
    cstat = dict(db.execute(cq.group_by(m.Case.status)).all())
    top = district_filter(select(m.Case, m.Work, m.RiskAssessment).join(m.Work, m.Work.work_id == m.Case.work_id).join(m.RiskAssessment, m.RiskAssessment.id == m.Case.assessment_id)
                          .where(m.Case.status.in_(["pending_assignment", "assigned", "under_review", "verification_requested"])).order_by(m.RiskAssessment.score.desc()).limit(8), u)
    if district: top = top.where(m.Work.district == district)
    pq = district_filter(select(m.Payment.paid_on, m.Payment.amount).join(m.Work, m.Work.work_id == m.Payment.work_id), u)
    if district: pq = pq.where(m.Work.district == district)
    trend = {}
    for d, a in db.execute(pq).all():
        if d: k = f"{d.year}-Q{(d.month - 1) // 3 + 1}"; trend[k] = trend.get(k, 0) + a
    return {"loaded": True, "as_of": settings.AS_OF, "data_source": db.execute(select(m.DatasetUpload.source).order_by(m.DatasetUpload.id.desc())).scalars().first(),
            "totals": {"works": len(rows), "sanctioned": sum(w.sanctioned_amount or 0 for w in rows), "expenditure": sum(w.expenditure or 0 for w in rows),
                       "completed": sum(1 for w in rows if done(w)), "delayed": sum(1 for w in rows if delayed(w))},
            "by_category": [{"name": k, "works": v[0], "sanctioned": v[1]} for k, v in sorted(by_cat.items())],
            "by_district": [{"name": k, "works": v[0], "sanctioned": v[1], "expenditure": v[2]} for k, v in sorted(by_dist.items())],
            "risk_distribution": risk, "case_status": cstat,
            "pending_investigations": sum(n for s, n in cstat.items() if s in ("pending_assignment", "assigned", "under_review", "verification_requested")),
            "high_priority": [{"case_id": c.id, "work_id": w.work_id, "name": w.name, "district": w.district, "score": a.score, "band": a.band, "status": c.status} for c, w, a in db.execute(top).all()],
            "expenditure_trend": [{"period": k, "amount": v} for k, v in sorted(trend.items())]}

@router.get("/audit")
def audit_list(entity: str | None = None, entity_id: str | None = None, page: int = 1, page_size: int = 50,
               u=Depends(require_roles("central_admin", "auditor")), db: Session = Depends(get_db)):
    st = select(m.AuditLog)
    if entity: st = st.where(m.AuditLog.entity == entity)
    if entity_id: st = st.where(m.AuditLog.entity_id == entity_id)
    total = db.execute(select(func.count()).select_from(st.subquery())).scalar()
    rows = db.execute(st.order_by(m.AuditLog.id.desc()).offset((page - 1) * page_size).limit(min(page_size, 200))).scalars()
    return {"total": total, "items": [{"id": a.id, "ts": a.ts, "actor": a.actor, "action": a.action, "entity": a.entity, "entity_id": a.entity_id, "payload": a.payload, "hash": a.hash[:12]} for a in rows]}

@router.get("/audit/verify")
def audit_verify(u=Depends(require_roles("central_admin", "auditor")), db: Session = Depends(get_db)):
    return audit.verify_chain(db)
