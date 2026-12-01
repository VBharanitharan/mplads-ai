import hashlib, json, datetime as dt
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..models import AuditLog

def _h(prev, ts, actor, action, entity, eid, payload):
    body = json.dumps([prev, ts, actor, action, entity, eid, payload], sort_keys=True, default=str)
    return hashlib.sha256(body.encode()).hexdigest()

def log(db: Session, actor: str, action: str, entity: str, entity_id: str, payload: dict | None = None):
    last = db.execute(select(AuditLog).order_by(AuditLog.id.desc()).limit(1)).scalar_one_or_none()
    prev = last.hash if last else "0" * 64
    ts = dt.datetime.now(dt.timezone.utc).isoformat(); payload = json.loads(json.dumps(payload or {}, default=str))
    row = AuditLog(ts=ts, actor=actor, action=action, entity=entity, entity_id=str(entity_id), payload=payload,
                   prev_hash=prev, hash=_h(prev, ts, actor, action, entity, str(entity_id), payload))
    db.add(row); db.flush(); return row

def verify_chain(db: Session) -> dict:
    prev = "0" * 64; n = 0
    for r in db.execute(select(AuditLog).order_by(AuditLog.id)).scalars():
        if r.prev_hash != prev or r.hash != _h(r.prev_hash, r.ts, r.actor, r.action, r.entity, r.entity_id, r.payload):
            return {"valid": False, "broken_at": r.id, "checked": n}
        prev = r.hash; n += 1
    return {"valid": True, "checked": n}
