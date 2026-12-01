"""Evidence helpers: distance-to-site, perceptual-hash matches (scope-aware masking of other districts' works)."""
from __future__ import annotations
import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session
from .. import models as m
from .access import can_view_work
from analytics.common import haversine_km

_LUT = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)
MAX_DIST = 28   # keep in sync with analytics config evidence.phash_max_distance

class EvidenceIndex:
    def __init__(self, db: Session):
        rows = db.execute(select(m.Evidence.id, m.Evidence.work_id, m.Evidence.sha256, m.Evidence.phash)).all()
        self.rows = [r for r in rows if r.phash and len(r.phash) == 64]
        self.M = np.stack([np.frombuffer(bytes.fromhex(r.phash), dtype=np.uint8) for r in self.rows]) if self.rows else np.zeros((0, 32), np.uint8)

    def matches(self, db: Session, user, ev_id: int, work_id: str):
        idx = next((i for i, r in enumerate(self.rows) if r.id == ev_id), None)
        if idx is None: return []
        dist = _LUT[self.M ^ self.M[idx]].sum(axis=1); out = []
        for j in np.nonzero(dist <= MAX_DIST)[0]:
            o = self.rows[j]
            if o.work_id == work_id: continue
            ow = db.get(m.Work, o.work_id)
            ok = ow is not None and can_view_work(user, ow)
            out.append({"evidence_id": o.id if ok else None, "other_work": o.work_id if ok else None, "other_work_name": ow.name if ok else None,
                        "restricted": not ok, "distance": int(dist[j]), "kind": "identical" if o.sha256 == self.rows[idx].sha256 else "near_identical"})
        return sorted(out, key=lambda x: x["distance"])[:3]

def items_for_work(db: Session, user, work: m.Work, index: EvidenceIndex | None = None):
    index = index or EvidenceIndex(db); out = []
    for e in db.execute(select(m.Evidence).where(m.Evidence.work_id == work.work_id).order_by(m.Evidence.id)).scalars():
        km = None
        if None not in (e.latitude, e.longitude, work.latitude, work.longitude):
            km = float(haversine_km(e.latitude, e.longitude, work.latitude, work.longitude))
        before = bool(e.captured_at and work.start_date and (work.start_date - e.captured_at.date()).days > 30)
        out.append({"id": e.id, "file_ref": e.file_ref, "captured_at": e.captured_at, "latitude": e.latitude, "longitude": e.longitude,
                    "distance_from_site_km": None if km is None else round(km, 2), "far_from_site": km is not None and km > 1.0,
                    "before_work_start": before, "has_image": bool(e.image_key), "sha256": e.sha256, "matches": index.matches(db, user, e.id, work.work_id)})
    return out
