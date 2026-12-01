"""DB <-> DataFrame bridge, file parsing and loading. Missing columns/values are tolerated (set to null)."""
from __future__ import annotations
import io, json
import numpy as np, pandas as pd
from fastapi import HTTPException
from sqlalchemy import select, delete, insert
from sqlalchemy.orm import Session
from .. import models as m
from analytics.common import DATE_COLS
from analytics.validation import validate

WORK_COLS = ["work_id", "name", "description", "category", "state", "district", "block", "ward", "terrain", "latitude", "longitude",
             "agency", "vendor_id", "estimated_amount", "sanctioned_amount", "expenditure", "quantity", "unit", "recommendation_date",
             "sanction_date", "start_date", "expected_completion_date", "actual_completion_date", "physical_progress",
             "completion_certificate", "asset_info"]
CHILD_COLS = {"payments": ["work_id", "amount", "paid_on", "payment_type", "remarks"],
              "progress_updates": ["work_id", "updated_on", "progress_pct", "remarks"],
              "evidence": ["work_id", "type", "file_ref", "sha256", "captured_at", "latitude", "longitude", "phash", "image_key", "variant"]}

DEVICE_COLS = ["device_id", "work_id", "device_type", "metric", "unit", "installed_on", "status", "status_note", "latitude", "longitude"]
READING_COLS = ["device_id", "date", "value"]

def read_table(content: bytes, filename: str, max_mb: int) -> pd.DataFrame:
    if len(content) > max_mb * 1024 * 1024: raise HTTPException(413, f"File exceeds {max_mb} MB")
    name = (filename or "").lower()
    try:
        if name.endswith(".csv"): return pd.read_csv(io.BytesIO(content), dtype={"work_id": str})
        if name.endswith((".xlsx", ".xls")): return pd.read_excel(io.BytesIO(content), dtype={"work_id": str})
    except Exception as e:
        raise HTTPException(400, f"Could not parse '{filename}': {e}")
    raise HTTPException(400, "Only .csv and .xlsx files are supported")

def normalise(df: pd.DataFrame, cols: list[str], date_cols=()) -> pd.DataFrame:
    df = df.copy(); df.columns = [str(c).strip().lower() for c in df.columns]
    for c in cols:
        if c not in df: df[c] = np.nan
    df = df[cols]
    for c in date_cols: df[c] = pd.to_datetime(df[c], errors="coerce")
    return df

def _records(df: pd.DataFrame, date_cols=(), dt_cols=()) -> list[dict]:
    out = []
    for r in df.to_dict("records"):
        for k, v in list(r.items()):
            if v is None or (isinstance(v, float) and np.isnan(v)) or v is pd.NaT: r[k] = None
            elif k in date_cols and hasattr(v, "date"): r[k] = v.date()
            elif k in dt_cols and hasattr(v, "to_pydatetime"): r[k] = v.to_pydatetime()
            elif isinstance(v, (np.integer,)): r[k] = int(v)
            elif isinstance(v, (np.floating,)): r[k] = float(v)
            elif isinstance(v, (np.bool_,)): r[k] = bool(v)
        out.append(r)
    return out

def ingest(db: Session, frames: dict, filename: str, source: str, user_id: int | None, as_of, replace=True) -> dict:
    works = normalise(frames["works"], WORK_COLS, DATE_COLS)
    if works["work_id"].isna().all(): raise HTTPException(400, "Column 'work_id' is required")
    if works["work_id"].isna().any(): raise HTTPException(400, "Some rows have an empty work_id")
    pays = normalise(frames["payments"], CHILD_COLS["payments"], ["paid_on"]) if frames.get("payments") is not None else pd.DataFrame(columns=CHILD_COLS["payments"])
    prog = normalise(frames["progress_updates"], CHILD_COLS["progress_updates"], ["updated_on"]) if frames.get("progress_updates") is not None else pd.DataFrame(columns=CHILD_COLS["progress_updates"])
    evid = normalise(frames["evidence"], CHILD_COLS["evidence"], ["captured_at"]) if frames.get("evidence") is not None else pd.DataFrame(columns=CHILD_COLS["evidence"])
    devs = normalise(frames["devices"], DEVICE_COLS, ["installed_on"]) if frames.get("devices") is not None else pd.DataFrame(columns=DEVICE_COLS)
    rds = normalise(frames["readings"], READING_COLS, ["date"]) if frames.get("readings") is not None else pd.DataFrame(columns=READING_COLS)
    if "variant" in evid: evid["variant"] = evid["variant"].map(lambda v: None if pd.isna(v) else int(v)).astype(object)
    dists = frames.get("districts")
    if dists is not None:
        dists = dists.copy(); dists.columns = [c.lower() for c in dists.columns]
    else:
        dists = pd.DataFrame([{"district": d.district, "state": d.state, "latitude": d.latitude, "longitude": d.longitude, "radius_km": d.radius_km}
                              for d in db.execute(select(m.District)).scalars()])
    if works["work_id"].duplicated().any():
        raise HTTPException(400, "Duplicate work_id values found; fix the file (Data Quality dashboard lists them after a clean upload)")
    raw = normalise(frames["works"], WORK_COLS)   # un-coerced, so unparseable dates are reported as INVALID_DATE
    issues, dq, summary = validate(raw, pays, evid, dists if len(dists) else None, pd.Timestamp(as_of))
    if replace:
        for t in (m.SensorReading, m.Device, m.ValidationIssue, m.DataQuality, m.Evidence, m.ProgressUpdate, m.Payment, m.Work):
            db.execute(delete(t))
    up = m.DatasetUpload(filename=filename, source=source, uploaded_by=user_id, row_count=len(works), summary=summary)
    db.add(up); db.flush()
    w = works.copy()
    w["asset_info"] = w["asset_info"].map(lambda v: json.loads(v) if isinstance(v, str) and v.strip().startswith("{") else None)
    w["ward"] = w["ward"].map(lambda v: None if pd.isna(v) else str(v))
    w["completion_certificate"] = w["completion_certificate"].map(lambda v: None if pd.isna(v) else str(v).lower() in ("true", "1", "yes"))
    recs = _records(w, DATE_COLS); [r.update({"data_source": source, "upload_id": up.id}) for r in recs]
    db.execute(insert(m.Work), recs)
    wid = set(works["work_id"])
    for model, df, dc, dtc in ((m.Payment, pays, ["paid_on"], []), (m.ProgressUpdate, prog, ["updated_on"], []), (m.Evidence, evid, [], ["captured_at"])):
        df = df[df["work_id"].isin(wid)]
        if len(df): db.execute(insert(model), _records(df, dc, dtc))
    devs = devs[devs["work_id"].isin(wid) & devs["device_id"].notna()].drop_duplicates("device_id")
    if len(devs):
        db.execute(insert(m.Device), _records(devs, ["installed_on"]))
        rds = rds[rds["device_id"].isin(set(devs["device_id"])) & rds["date"].notna() & rds["value"].notna()].rename(columns={"date": "reading_date"})
        for i in range(0, len(rds), 5000):
            db.execute(insert(m.SensorReading), _records(rds.iloc[i:i + 5000], ["reading_date"]))
    if len(dists):
        db.execute(delete(m.District)); db.execute(insert(m.District), _records(dists[["district", "state", "latitude", "longitude", "radius_km"]]))
    if len(issues):
        i = issues.copy(); i["upload_id"] = up.id; i["message"] = i["message"].str[:300]
        db.execute(insert(m.ValidationIssue), _records(i))
    db.execute(insert(m.DataQuality), _records(dq))
    db.flush()
    return {"upload_id": up.id, "rows": len(works), "validation": summary}

def load_frames(db: Session) -> dict:
    def frame(model, cols=None):
        rows = [{c.name: getattr(o, c.name) for c in model.__table__.columns} for o in db.execute(select(model)).scalars()]
        return pd.DataFrame(rows)
    works = frame(m.Work)
    pays, prog, evid, dists = frame(m.Payment), frame(m.ProgressUpdate), frame(m.Evidence), frame(m.District)
    devs = frame(m.Device)
    rds = pd.DataFrame([{"device_id": d, "date": dd, "value": v} for d, dd, v in db.execute(select(m.SensorReading.device_id, m.SensorReading.reading_date, m.SensorReading.value)).all()])
    return {"works": works.drop(columns=["data_source", "upload_id"], errors="ignore"), "payments": pays, "progress_updates": prog, "evidence": evid, "districts": dists,
            "devices": devs, "readings": rds}
