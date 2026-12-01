from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..core.db import get_db
from ..core.security import current_user
from .. import models as m
from ..services.access import district_filter
from .works import latest_run_id

router = APIRouter(prefix="/api/iot", tags=["iot"])

@router.get("/summary")
def summary(u=Depends(current_user), db: Session = Depends(get_db)):
    """Counts for the Asset Monitoring page (SIMULATED devices)."""
    st = district_filter(select(m.Device.status, func.count()).join(m.Work, m.Work.work_id == m.Device.work_id), u).group_by(m.Device.status)
    by_status = dict(db.execute(st).all()); rid = latest_run_id(db); flagged = 0
    if rid:
        q = district_filter(select(func.count()).select_from(m.EngineResult).join(m.Work, m.Work.work_id == m.EngineResult.work_id)
                            .where(m.EngineResult.run_id == rid, m.EngineResult.engine == "iot", m.EngineResult.severity >= 0.3), u)
        flagged = db.execute(q).scalar()
    return {"devices": sum(by_status.values()), "by_status": by_status, "flagged_works": flagged, "label": "Simulated devices and readings"}

@router.get("/review")
def review(page: int = 1, page_size: int = 8, u=Depends(current_user), db: Session = Depends(get_db)):
    rid = latest_run_id(db)
    if not rid: return {"total": 0, "items": []}
    st = district_filter(select(m.EngineResult, m.Work).join(m.Work, m.Work.work_id == m.EngineResult.work_id)
                         .where(m.EngineResult.run_id == rid, m.EngineResult.engine == "iot", m.EngineResult.severity >= 0.3), u)
    total = db.execute(select(func.count()).select_from(st.subquery())).scalar(); items = []
    for er, w in db.execute(st.order_by(m.EngineResult.severity.desc(), m.Work.work_id).offset((page - 1) * page_size).limit(min(page_size, 20))).all():
        devs = []
        for dv in db.execute(select(m.Device).where(m.Device.work_id == w.work_id)).scalars():
            ser = db.execute(select(m.SensorReading.reading_date, m.SensorReading.value).where(m.SensorReading.device_id == dv.device_id)
                             .order_by(m.SensorReading.reading_date.desc()).limit(45)).all()
            devs.append({"device_id": dv.device_id, "type": dv.device_type, "metric": dv.metric, "unit": dv.unit, "status": dv.status, "status_note": dv.status_note,
                         "series": [{"d": str(d), "v": v} for d, v in reversed(ser)]})
        case = db.execute(select(m.Case).where(m.Case.work_id == w.work_id).order_by(m.Case.id.desc())).scalars().first()
        items.append({"work_id": w.work_id, "name": w.name, "district": w.district, "category": w.category, "severity": er.severity, "reasons": er.reasons,
                      "case_id": case.id if case else None, "devices": devs})
    return {"total": total, "items": items}
