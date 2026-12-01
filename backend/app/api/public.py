"""PUBLIC transparency API (no login). Deliberately separate from the internal system:
  * reads ONLY the works table, ONLY an explicit whitelist of publicly disclosable fields
  * never touches risk scores, alerts, cases, notes, evidence, data-quality results, vendors, agencies or asset notes
  * simple per-IP rate limit (behind a proxy the first X-Forwarded-For address is used)
In production this should additionally run under a read-only database role limited to a `public` schema of views."""
import sys, pathlib, time, collections, datetime as dt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select, func, or_, and_
from sqlalchemy.orm import Session
from ..core.config import settings
from ..core.db import get_db
from .. import models as m

NOTICE = "Prototype demonstration using SIMULATED data. This is not the official MPLADS website or a Government of India service."
_hits: dict[str, collections.deque] = collections.defaultdict(collections.deque)
LIMIT, WINDOW = 240, 60

def rate_limit(request: Request):
    ip = (request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "unknown"))
    now = time.time(); q = _hits[ip]
    while q and now - q[0] > WINDOW: q.popleft()
    if len(q) >= LIMIT: raise HTTPException(429, "Too many requests; please slow down")
    q.append(now)

router = APIRouter(prefix="/api/public", tags=["public"], dependencies=[Depends(rate_limit)])
W = m.Work
def _as_of(): return dt.date.fromisoformat(settings.AS_OF)

def _done(): return or_(W.actual_completion_date.isnot(None), W.physical_progress >= 100)
def _status_expr(status: str):
    if status == "Completed": return _done()
    if status == "Not started": return and_(~_done(), or_(W.start_date.is_(None), W.start_date > _as_of()))
    return and_(~_done(), W.start_date <= _as_of())

def status_of(w) -> str:
    if w.actual_completion_date is not None or (w.physical_progress or 0) >= 100: return "Completed"
    if w.start_date is None or w.start_date > _as_of(): return "Not started"
    return "In progress"

def _item(w):
    prog = w.physical_progress if w.physical_progress is not None and 0 <= w.physical_progress <= 100 else None
    return {"work_id": w.work_id, "name": w.name, "category": w.category, "state": w.state, "district": w.district, "block": w.block,
            "sanctioned_amount": w.sanctioned_amount, "expenditure": w.expenditure, "progress": prog, "status": status_of(w),
            "sanction_date": w.sanction_date, "expected_completion_date": w.expected_completion_date, "actual_completion_date": w.actual_completion_date}

@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    rows = db.execute(select(W.work_id, W.name, W.category, W.state, W.district, W.sanctioned_amount, W.expenditure, W.physical_progress,
                             W.start_date, W.actual_completion_date, W.expected_completion_date, W.sanction_date, W.block)).all()
    by_cat, by_dist, status = {}, {}, {"Completed": 0, "In progress": 0, "Not started": 0}
    for w in rows:
        status[status_of(w)] += 1
        c = by_cat.setdefault(w.category or "Other", [0, 0.0]); c[0] += 1; c[1] += w.sanctioned_amount or 0
        d = by_dist.setdefault((w.state or "", w.district or "Other"), [0, 0.0, 0.0]); d[0] += 1; d[1] += w.sanctioned_amount or 0; d[2] += w.expenditure or 0
    recent = sorted([w for w in rows if w.actual_completion_date], key=lambda w: w.actual_completion_date, reverse=True)[:8]
    return {"notice": NOTICE, "data_as_on": settings.AS_OF,
            "totals": {"works": len(rows), "sanctioned": sum(w.sanctioned_amount or 0 for w in rows), "expenditure": sum(w.expenditure or 0 for w in rows), **{k.lower().replace(" ", "_"): v for k, v in status.items()}},
            "by_category": [{"name": k, "works": v[0], "sanctioned": v[1]} for k, v in sorted(by_cat.items())],
            "by_district": [{"state": k[0], "name": k[1], "works": v[0], "sanctioned": v[1], "expenditure": v[2]} for k, v in sorted(by_dist.items())],
            "recently_completed": [_item(w) for w in recent]}

@router.get("/filters")
def filters(db: Session = Depends(get_db)):
    q = lambda col: [r for r in db.execute(select(col).distinct().order_by(col)).scalars() if r]
    pairs = db.execute(select(W.state, W.district).distinct().order_by(W.state, W.district)).all()
    return {"states": q(W.state), "categories": q(W.category), "districts": [{"state": s, "name": d} for s, d in pairs if d], "statuses": ["Completed", "In progress", "Not started"]}

@router.get("/works")
def works(q: str | None = None, state: str | None = None, district: str | None = None, category: str | None = None, status: str | None = None,
          page: int = 1, page_size: int = 20, db: Session = Depends(get_db)):
    st = select(W)
    if state: st = st.where(W.state == state)
    if district: st = st.where(W.district == district)
    if category: st = st.where(W.category == category)
    if status in ("Completed", "In progress", "Not started"): st = st.where(_status_expr(status))
    if q: st = st.where(or_(W.name.ilike(f"%{q[:80]}%"), W.work_id.ilike(f"%{q[:80]}%")))
    total = db.execute(select(func.count()).select_from(st.subquery())).scalar()
    page = max(page, 1); rows = db.execute(st.order_by(W.work_id).offset((page - 1) * page_size).limit(min(max(page_size, 1), 50))).scalars().all()
    return {"notice": NOTICE, "total": total, "page": page, "items": [_item(w) for w in rows]}

@router.get("/works/{work_id}")
def work(work_id: str, db: Session = Depends(get_db)):
    w = db.get(W, work_id)
    if not w: raise HTTPException(404, "Work not found")
    d = _item(w) | {"description": w.description, "ward": w.ward, "quantity": w.quantity, "unit": w.unit, "start_date": w.start_date,
                    "latitude": None if w.latitude is None else round(w.latitude, 3), "longitude": None if w.longitude is None else round(w.longitude, 3),
                    "notice": NOTICE, "data_as_on": settings.AS_OF}
    return d

@router.get("/map")
def map_points(state: str | None = None, district: str | None = None, category: str | None = None, db: Session = Depends(get_db)):
    st = select(W.work_id, W.name, W.category, W.latitude, W.longitude, W.physical_progress, W.start_date, W.actual_completion_date).where(W.latitude.isnot(None), W.latitude.between(-90, 90))
    if state: st = st.where(W.state == state)
    if district: st = st.where(W.district == district)
    if category: st = st.where(W.category == category)
    return [{"id": r.work_id, "name": r.name, "category": r.category, "lat": round(r.latitude, 3), "lng": round(r.longitude, 3), "status": status_of(r)} for r in db.execute(st.limit(3000)).all()]

@router.get("/illustration/{category}")
def illustration(category: str, width: int = 480):
    """Representative simulated ILLUSTRATION for a work category (not a photograph of any real work)."""
    root = pathlib.Path(__file__).resolve().parents[3]
    if str(root) not in sys.path: sys.path.insert(0, str(root))
    from simulation.render import draw_scene
    import io
    from PIL import Image
    width = min(max(width, 160), 960)
    img = draw_scene(f"public-{category[:40]}", category[:40]).resize((width, int(width * 400 / 640)), Image.LANCZOS)
    buf = io.BytesIO(); img.save(buf, "PNG", optimize=True)
    return Response(buf.getvalue(), media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})
