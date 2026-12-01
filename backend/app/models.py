"""Relational schema (SQLAlchemy 2.0). Works on PostgreSQL (target) and SQLite (tests/dev)."""
import datetime as dt
from sqlalchemy import (String, Integer, Float, Boolean, Date, DateTime, Text, JSON, ForeignKey, Index, event, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .core.db import Base

def now(): return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120)); email: Mapped[str] = mapped_column(String(160), unique=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    role: Mapped[str] = mapped_column(String(30))   # central_admin | district_officer | auditor
    district: Mapped[str | None] = mapped_column(String(80), nullable=True)   # scope for district_officer
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class District(Base):
    __tablename__ = "districts"
    district: Mapped[str] = mapped_column(String(80), primary_key=True); state: Mapped[str] = mapped_column(String(80))
    latitude: Mapped[float] = mapped_column(Float); longitude: Mapped[float] = mapped_column(Float); radius_km: Mapped[float] = mapped_column(Float)

class DatasetUpload(Base):
    __tablename__ = "dataset_uploads"
    id: Mapped[int] = mapped_column(primary_key=True); filename: Mapped[str] = mapped_column(String(200))
    source: Mapped[str] = mapped_column(String(40))   # upload | simulated
    uploaded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    row_count: Mapped[int] = mapped_column(Integer); summary: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=now)

class Work(Base):
    __tablename__ = "works"
    work_id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str | None] = mapped_column(String(300)); description: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(80), index=True); state: Mapped[str | None] = mapped_column(String(80))
    district: Mapped[str | None] = mapped_column(String(80), index=True); block: Mapped[str | None] = mapped_column(String(80))
    ward: Mapped[str | None] = mapped_column(String(20)); terrain: Mapped[str | None] = mapped_column(String(20))
    latitude: Mapped[float | None] = mapped_column(Float); longitude: Mapped[float | None] = mapped_column(Float)
    agency: Mapped[str | None] = mapped_column(String(40)); vendor_id: Mapped[str | None] = mapped_column(String(40))
    estimated_amount: Mapped[float | None] = mapped_column(Float); sanctioned_amount: Mapped[float | None] = mapped_column(Float)
    expenditure: Mapped[float | None] = mapped_column(Float); quantity: Mapped[float | None] = mapped_column(Float)
    unit: Mapped[str | None] = mapped_column(String(20))
    recommendation_date: Mapped[dt.date | None] = mapped_column(Date); sanction_date: Mapped[dt.date | None] = mapped_column(Date)
    start_date: Mapped[dt.date | None] = mapped_column(Date); expected_completion_date: Mapped[dt.date | None] = mapped_column(Date)
    actual_completion_date: Mapped[dt.date | None] = mapped_column(Date)
    physical_progress: Mapped[float | None] = mapped_column(Float)
    completion_certificate: Mapped[bool | None] = mapped_column(Boolean)
    asset_info: Mapped[dict | None] = mapped_column(JSON)
    data_source: Mapped[str] = mapped_column(String(40), default="upload"); upload_id: Mapped[int | None] = mapped_column(Integer)

class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[int] = mapped_column(primary_key=True); work_id: Mapped[str] = mapped_column(ForeignKey("works.work_id"), index=True)
    amount: Mapped[float] = mapped_column(Float); paid_on: Mapped[dt.date | None] = mapped_column(Date)
    payment_type: Mapped[str | None] = mapped_column(String(30)); remarks: Mapped[str | None] = mapped_column(String(300))

class ProgressUpdate(Base):
    __tablename__ = "progress_updates"
    id: Mapped[int] = mapped_column(primary_key=True); work_id: Mapped[str] = mapped_column(ForeignKey("works.work_id"), index=True)
    updated_on: Mapped[dt.date | None] = mapped_column(Date); progress_pct: Mapped[float | None] = mapped_column(Float)
    remarks: Mapped[str | None] = mapped_column(String(300))

class Evidence(Base):
    __tablename__ = "evidence"
    id: Mapped[int] = mapped_column(primary_key=True); work_id: Mapped[str] = mapped_column(ForeignKey("works.work_id"), index=True)
    type: Mapped[str | None] = mapped_column(String(30)); file_ref: Mapped[str | None] = mapped_column(String(300))
    sha256: Mapped[str | None] = mapped_column(String(64), index=True); captured_at: Mapped[dt.datetime | None] = mapped_column(DateTime)
    latitude: Mapped[float | None] = mapped_column(Float); longitude: Mapped[float | None] = mapped_column(Float)
    phash: Mapped[str | None] = mapped_column(String(64))        # 256-bit perceptual difference hash (hex)
    image_key: Mapped[str | None] = mapped_column(String(64))    # SIMULATION: seed used to draw the illustrative image
    variant: Mapped[int | None] = mapped_column(Integer)         # SIMULATION: 1 = edited copy

class Device(Base):
    """SIMULATED IoT monitoring device registered against a work."""
    __tablename__ = "devices"
    device_id: Mapped[str] = mapped_column(String(20), primary_key=True); work_id: Mapped[str] = mapped_column(ForeignKey("works.work_id"), index=True)
    device_type: Mapped[str | None] = mapped_column(String(40)); metric: Mapped[str | None] = mapped_column(String(30)); unit: Mapped[str | None] = mapped_column(String(20))
    installed_on: Mapped[dt.date | None] = mapped_column(Date); status: Mapped[str | None] = mapped_column(String(30)); status_note: Mapped[str | None] = mapped_column(String(200))
    latitude: Mapped[float | None] = mapped_column(Float); longitude: Mapped[float | None] = mapped_column(Float)

class SensorReading(Base):
    """Daily aggregate reading from a device (e.g. lit hours, flow m3, kWh)."""
    __tablename__ = "sensor_readings"
    id: Mapped[int] = mapped_column(primary_key=True); device_id: Mapped[str] = mapped_column(ForeignKey("devices.device_id"))
    reading_date: Mapped[dt.date] = mapped_column(Date); value: Mapped[float] = mapped_column(Float)
    __table_args__ = (Index("ix_reading_dev_date", "device_id", "reading_date"),)

class ValidationIssue(Base):
    __tablename__ = "validation_issues"
    id: Mapped[int] = mapped_column(primary_key=True); upload_id: Mapped[int] = mapped_column(Integer, index=True)
    work_id: Mapped[str] = mapped_column(String(40), index=True); field: Mapped[str | None] = mapped_column(String(60))
    rule_code: Mapped[str] = mapped_column(String(50)); severity: Mapped[str] = mapped_column(String(10)); message: Mapped[str] = mapped_column(String(300))

class DataQuality(Base):
    __tablename__ = "data_quality_scores"
    work_id: Mapped[str] = mapped_column(String(40), primary_key=True); completeness: Mapped[float] = mapped_column(Float)
    validity: Mapped[float] = mapped_column(Float); dq_score: Mapped[float] = mapped_column(Float)

class ModelConfig(Base):
    __tablename__ = "model_configs"
    id: Mapped[int] = mapped_column(primary_key=True); version: Mapped[str] = mapped_column(String(40)); config: Mapped[dict] = mapped_column(JSON)
    active: Mapped[bool] = mapped_column(Boolean, default=True); created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=now)

class DetectionRun(Base):
    __tablename__ = "detection_runs"
    id: Mapped[int] = mapped_column(primary_key=True); config_id: Mapped[int] = mapped_column(ForeignKey("model_configs.id"))
    config_snapshot: Mapped[dict] = mapped_column(JSON); data_checksum: Mapped[str] = mapped_column(String(40))
    code_version: Mapped[str] = mapped_column(String(40)); n_works: Mapped[int] = mapped_column(Integer)
    started_at: Mapped[dt.datetime] = mapped_column(DateTime, default=now); triggered_by: Mapped[int | None] = mapped_column(Integer)

class EngineResult(Base):
    __tablename__ = "engine_results"
    id: Mapped[int] = mapped_column(primary_key=True); run_id: Mapped[int] = mapped_column(ForeignKey("detection_runs.id"))
    work_id: Mapped[str] = mapped_column(String(40)); engine: Mapped[str] = mapped_column(String(20))
    applicable: Mapped[bool] = mapped_column(Boolean); severity: Mapped[float] = mapped_column(Float); confidence: Mapped[float] = mapped_column(Float)
    reasons: Mapped[list] = mapped_column(JSON); evidence: Mapped[dict] = mapped_column(JSON); comparison_group: Mapped[dict | None] = mapped_column(JSON)
    __table_args__ = (Index("ix_engine_run_work", "run_id", "work_id"),)

class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    id: Mapped[int] = mapped_column(primary_key=True); run_id: Mapped[int] = mapped_column(ForeignKey("detection_runs.id"))
    work_id: Mapped[str] = mapped_column(String(40)); score: Mapped[float] = mapped_column(Float); band: Mapped[str] = mapped_column(String(10))
    alert: Mapped[bool] = mapped_column(Boolean); coverage: Mapped[float] = mapped_column(Float); reliability: Mapped[float | None] = mapped_column(Float)
    contributions: Mapped[dict] = mapped_column(JSON); reasons: Mapped[list] = mapped_column(JSON)
    not_evaluable: Mapped[list] = mapped_column(JSON); data_quality_at_time: Mapped[float | None] = mapped_column(Float)
    __table_args__ = (Index("ix_ra_run_score", "run_id", "score"), Index("ix_ra_run_work", "run_id", "work_id"))

class Case(Base):
    __tablename__ = "cases"
    id: Mapped[int] = mapped_column(primary_key=True); work_id: Mapped[str] = mapped_column(ForeignKey("works.work_id"), index=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("risk_assessments.id"))
    alert_snapshot: Mapped[dict] = mapped_column(JSON)    # frozen at creation; later re-runs never change it
    status: Mapped[str] = mapped_column(String(30), default="pending_assignment", index=True)
    assigned_to: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    outcome_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=now); closed_at: Mapped[dt.datetime | None] = mapped_column(DateTime)

class CaseNote(Base):
    __tablename__ = "case_notes"
    id: Mapped[int] = mapped_column(primary_key=True); case_id: Mapped[int] = mapped_column(ForeignKey("cases.id"), index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id")); body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=now)

class ReviewFeedback(Base):
    """Officer outcomes. NOT used for retraining unless validated=True (needs a second reviewer)."""
    __tablename__ = "review_feedback"
    id: Mapped[int] = mapped_column(primary_key=True); case_id: Mapped[int] = mapped_column(ForeignKey("cases.id"))
    label: Mapped[str] = mapped_column(String(30)); reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    second_reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True); validated: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=now)

class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True); ts: Mapped[str] = mapped_column(String(40))
    actor: Mapped[str] = mapped_column(String(160)); action: Mapped[str] = mapped_column(String(60)); entity: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[str] = mapped_column(String(60), index=True); payload: Mapped[dict] = mapped_column(JSON)
    prev_hash: Mapped[str] = mapped_column(String(64)); hash: Mapped[str] = mapped_column(String(64))

@event.listens_for(AuditLog, "before_update")
def _no_update(*a): raise RuntimeError("audit_log is append-only")
@event.listens_for(AuditLog, "before_delete")
def _no_delete(*a): raise RuntimeError("audit_log is append-only")

class SimGroundTruth(Base):
    """SIMULATION ONLY. Never read by detection code."""
    __tablename__ = "sim_ground_truth"
    work_id: Mapped[str] = mapped_column(String(40), primary_key=True); scenario_type: Mapped[str] = mapped_column(String(40))
    group_id: Mapped[str | None] = mapped_column(String(40)); is_anomaly: Mapped[bool] = mapped_column(Boolean)
    is_legit_unusual: Mapped[bool] = mapped_column(Boolean); note: Mapped[str | None] = mapped_column(String(200))

class EvaluationResult(Base):
    __tablename__ = "evaluation_results"
    id: Mapped[int] = mapped_column(primary_key=True); run_id: Mapped[int] = mapped_column(Integer); dataset_label: Mapped[str] = mapped_column(String(80))
    result: Mapped[dict] = mapped_column(JSON); created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=now)
