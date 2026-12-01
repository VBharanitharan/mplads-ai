from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..core.db import get_db
from ..core.security import current_user, require_roles
from .. import models as m
from ..services import audit, workflow
from ..services.explain import explain, EXPLAIN
from ..services.access import district_filter, can_view_work, assert_modify

router = APIRouter(prefix="/api", tags=["cases"])
SORTS = {"score": m.RiskAssessment.score, "created": m.Case.created_at, "district": m.Work.district, "status": m.Case.status}

def _get_case(db, u, cid):
    c = db.get(m.Case, cid); w = db.get(m.Work, c.work_id) if c else None
    if not c or not can_view_work(u, w): raise HTTPException(404, "Case not found")
    return c, w

@router.get("/queue")
def queue(q: str | None = None, status: str | None = None, band: str | None = None, district: str | None = None, category: str | None = None,
          assigned_to: int | None = None, open_only: bool = False, sort: str = "score", desc: bool = True, page: int = 1, page_size: int = 25,
          u=Depends(current_user), db: Session = Depends(get_db)):
    st = (select(m.Case, m.Work, m.RiskAssessment, m.DataQuality, m.User).join(m.Work, m.Work.work_id == m.Case.work_id)
          .join(m.RiskAssessment, m.RiskAssessment.id == m.Case.assessment_id).outerjoin(m.DataQuality, m.DataQuality.work_id == m.Work.work_id)
          .outerjoin(m.User, m.User.id == m.Case.assigned_to))
    st = district_filter(st, u)
    if status: st = st.where(m.Case.status == status)
    if open_only: st = st.where(m.Case.status.notin_(["closed", "false_positive", "data_error"]))
    if band: st = st.where(m.RiskAssessment.band == band)
    if district: st = st.where(m.Work.district == district)
    if category: st = st.where(m.Work.category == category)
    if assigned_to: st = st.where(m.Case.assigned_to == assigned_to)
    if q: st = st.where(m.Work.name.ilike(f"%{q}%") | m.Work.work_id.ilike(f"%{q}%"))
    total = db.execute(select(func.count()).select_from(st.subquery())).scalar()
    col = SORTS.get(sort, SORTS["score"]); st = st.order_by(col.desc() if desc else col.asc(), m.Case.id)
    items = []
    for c, w, a, dq, usr in db.execute(st.offset((page - 1) * page_size).limit(min(page_size, 100))).all():
        reasons = [r for x in a.reasons for r in x["reasons"][:1]][:3]
        top = max(a.reasons, key=lambda x: x["severity"], default=None)
        items.append({"headline": EXPLAIN[top["engine"]][0] if top and top["engine"] in EXPLAIN else "Review suggested", "case_id": c.id, "work_id": w.work_id, "name": w.name, "district": w.district, "category": w.category, "score": a.score, "band": a.band,
                      "reasons": reasons, "engines": [x["engine"] for x in a.reasons], "data_quality": dq.dq_score if dq else None, "flagged_on": c.created_at,
                      "assigned_to": usr.name if usr else None, "status": c.status})
    return {"total": total, "page": page, "items": items}

@router.get("/cases/{cid}")
def case_detail(cid: int, u=Depends(current_user), db: Session = Depends(get_db)):
    c, w = _get_case(db, u, cid)
    notes = [{"id": n.id, "author": db.get(m.User, n.author_id).name, "body": n.body, "created_at": n.created_at} for n in db.execute(select(m.CaseNote).where(m.CaseNote.case_id == cid).order_by(m.CaseNote.id)).scalars()]
    hist = [{"ts": a.ts, "actor": a.actor, "action": a.action, "payload": a.payload} for a in db.execute(select(m.AuditLog).where(m.AuditLog.entity == "case", m.AuditLog.entity_id == str(cid)).order_by(m.AuditLog.id)).scalars()]
    can = u.role == "central_admin" or (u.role == "district_officer" and w.district == u.district)
    return {"id": c.id, "work_id": c.work_id, "work_name": w.name, "district": w.district, "status": c.status, "assigned_to": c.assigned_to, "alert_snapshot": c.alert_snapshot,
            "outcome_reason": c.outcome_reason, "created_at": c.created_at, "closed_at": c.closed_at, "notes": notes, "history": hist,
            "allowed_transitions": workflow.TRANSITIONS[c.status] if can else [], "can_modify": can,
            "recommended_verification": _recommend(c.alert_snapshot), "explanations": explain(c.alert_snapshot)}

def _recommend(snap):
    rec = {"cost": "Compare unit rate against the schedule of rates and the comparison group; request the technical estimate and any special-specification note.",
           "duplicate": "Compare scope, location and asset details of the matched works; check the phase plan and joint inspection records.",
           "payment": "Reconcile payment vouchers against measurement books and milestone/advance conditions; request the payment terms.",
           "delay": "Request the latest progress report and any documented cause of delay; consider a site inspection.",
           "evidence": "Request original photo files with metadata and the uploading officer's account; consider a field visit."}
    return [rec[r["engine"]] for r in snap.get("reasons", []) if r["engine"] in rec]

class AssignBody(BaseModel): user_id: int
@router.post("/cases/{cid}/assign")
def assign(cid: int, b: AssignBody, u=Depends(require_roles("central_admin", "district_officer")), db: Session = Depends(get_db)):
    c, w = _get_case(db, u, cid); assert_modify(u, w)
    t = db.get(m.User, b.user_id)
    if not t or not t.active or t.role not in ("district_officer", "central_admin") or (t.role == "district_officer" and t.district != w.district):
        raise HTTPException(422, "Assignee must be an active officer with authority over this district")
    if c.status not in ("pending_assignment", "assigned", "under_review"): raise HTTPException(409, f"Cannot assign in status '{c.status}'")
    old = c.status; c.assigned_to = t.id
    if c.status == "pending_assignment": c.status = "assigned"
    audit.log(db, u.email, "case_assigned", "case", cid, {"assignee": t.email, "from_status": old, "to_status": c.status}); db.commit()
    return {"status": c.status, "assigned_to": t.id}

class StatusBody(BaseModel): status: str; note: str | None = Field(None, max_length=4000)
@router.post("/cases/{cid}/status")
def set_status(cid: int, b: StatusBody, u=Depends(require_roles("central_admin", "district_officer")), db: Session = Depends(get_db)):
    c, w = _get_case(db, u, cid); assert_modify(u, w)
    workflow.check_transition(c.status, b.status, b.note)
    if b.status == "under_review" and not c.assigned_to: raise HTTPException(409, "Assign the case before starting review")
    old = c.status; c.status = b.status
    if b.note: db.add(m.CaseNote(case_id=cid, author_id=u.id, body=f"[{old} -> {b.status}] {b.note}"))
    if b.status in workflow.FEEDBACK_LABEL: db.add(m.ReviewFeedback(case_id=cid, label=workflow.FEEDBACK_LABEL[b.status], reviewer_id=u.id, validated=False))
    if b.status in ("verified_concern", "false_positive", "data_error", "closed", "escalated"): c.outcome_reason = b.note
    if b.status == "closed":
        import datetime as dt; c.closed_at = dt.datetime.utcnow()
    audit.log(db, u.email, "status_changed", "case", cid, {"from": old, "to": b.status, "note": b.note,
              "disclaimer": "'verified_concern' is not a legal finding of fraud"} if b.status == "verified_concern" else {"from": old, "to": b.status, "note": b.note})
    db.commit(); return {"status": c.status}

class NoteBody(BaseModel): body: str = Field(min_length=1, max_length=4000)
@router.post("/cases/{cid}/notes")
def add_note(cid: int, b: NoteBody, u=Depends(require_roles("central_admin", "district_officer")), db: Session = Depends(get_db)):
    c, w = _get_case(db, u, cid); assert_modify(u, w)
    n = m.CaseNote(case_id=cid, author_id=u.id, body=b.body.strip()); db.add(n); db.flush()
    audit.log(db, u.email, "note_added", "case", cid, {"note_id": n.id, "body": b.body.strip()}); db.commit(); return {"id": n.id}

@router.post("/cases/{cid}/feedback/confirm")
def confirm_feedback(cid: int, u=Depends(require_roles("central_admin", "auditor")), db: Session = Depends(get_db)):
    """Second-reviewer validation. Only validated feedback may ever be used for calibration (no automatic retraining)."""
    c, w = _get_case(db, u, cid)
    fb = db.execute(select(m.ReviewFeedback).where(m.ReviewFeedback.case_id == cid).order_by(m.ReviewFeedback.id.desc())).scalars().first()
    if not fb: raise HTTPException(404, "No feedback recorded for this case")
    if fb.reviewer_id == u.id: raise HTTPException(409, "A different reviewer must confirm the feedback")
    fb.second_reviewer_id = u.id; fb.validated = True
    audit.log(db, u.email, "feedback_validated", "case", cid, {"label": fb.label}); db.commit(); return {"validated": True, "label": fb.label}
