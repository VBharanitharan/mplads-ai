import sys, pathlib
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..core.db import get_db
from ..core.security import current_user
from .. import models as m
from ..services import evidence as evsvc
from ..services.access import can_view_work, district_filter
from .works import latest_run_id

router = APIRouter(prefix="/api/evidence", tags=["evidence"])

@router.get("/{eid}/image")
def image(eid: int, width: int = 640, u=Depends(current_user), db: Session = Depends(get_db)):
    """Serves an ILLUSTRATIVE simulated image. For real uploads this would stream the stored (access-controlled) file."""
    e = db.get(m.Evidence, eid); w = db.get(m.Work, e.work_id) if e else None
    if not e or not can_view_work(u, w): raise HTTPException(404, "Evidence not found")
    if not e.image_key: raise HTTPException(404, "No image file attached to this evidence record")
    root = pathlib.Path(__file__).resolve().parents[3]
    if str(root) not in sys.path: sys.path.insert(0, str(root))
    from simulation.render import render_png
    png = render_png(e.image_key, w.category or "", int(e.variant or 0), e.captured_at.isoformat() if e.captured_at else "", e.latitude, e.longitude, min(max(width, 160), 960))
    return Response(png, media_type="image/png", headers={"Cache-Control": "private, max-age=3600"})

@router.get("/review")
def review(page: int = 1, page_size: int = 12, u=Depends(current_user), db: Session = Depends(get_db)):
    rid = latest_run_id(db)
    if not rid: return {"total": 0, "items": []}
    st = (select(m.EngineResult, m.Work).join(m.Work, m.Work.work_id == m.EngineResult.work_id)
          .where(m.EngineResult.run_id == rid, m.EngineResult.engine == "evidence", m.EngineResult.severity >= 0.3))
    st = district_filter(st, u)
    total = db.execute(select(func.count()).select_from(st.subquery())).scalar()
    rows = db.execute(st.order_by(m.EngineResult.severity.desc(), m.Work.work_id).offset((page - 1) * page_size).limit(min(page_size, 30))).all()
    idx = evsvc.EvidenceIndex(db); items = []
    for er, w in rows:
        ev = evsvc.items_for_work(db, u, w, idx)
        case = db.execute(select(m.Case).where(m.Case.work_id == w.work_id).order_by(m.Case.id.desc())).scalars().first()
        flagged = [e for e in ev if e["matches"] or e["far_from_site"] or e["before_work_start"]] or ev[:1]
        items.append({"work_id": w.work_id, "name": w.name, "district": w.district, "category": w.category, "severity": er.severity, "reasons": er.reasons,
                      "case_id": case.id if case else None, "photos": flagged[:2]})
    return {"total": total, "items": items}
