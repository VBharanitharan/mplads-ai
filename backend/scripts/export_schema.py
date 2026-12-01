"""Regenerate backend/sql/schema_postgres.sql from the SQLAlchemy models.   python backend/scripts/export_schema.py"""
import os, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "backend")); os.environ["DATABASE_URL"] = "sqlite://"
from sqlalchemy.schema import CreateTable, CreateIndex
from sqlalchemy.dialects import postgresql
from app import models  # noqa: F401
from app.core.db import Base
d = postgresql.dialect(); out = ["-- MPLADS prototype schema (PostgreSQL). Generated from backend/app/models.py by backend/scripts/export_schema.py"]
for t in Base.metadata.sorted_tables:
    if t.name == "sim_ground_truth": out.append("-- SIMULATION ONLY (never read by detection code; do not load in production)")
    out.append(str(CreateTable(t).compile(dialect=d)).strip() + ";")
    out += [str(CreateIndex(i).compile(dialect=d)).strip() + ";" for i in sorted(t.indexes, key=lambda i: i.name)]
out.append("""-- Append-only enforcement for audit_log (defence in depth on top of the ORM guard and the hash chain):
-- REVOKE UPDATE, DELETE, TRUNCATE ON audit_log FROM app_user;   -- replace app_user with the API's DB role
-- CREATE FUNCTION audit_log_immutable() RETURNS trigger AS $$ BEGIN RAISE EXCEPTION 'audit_log is append-only'; END; $$ LANGUAGE plpgsql;
-- CREATE TRIGGER audit_log_no_change BEFORE UPDATE OR DELETE ON audit_log FOR EACH ROW EXECUTE FUNCTION audit_log_immutable();""")
(ROOT / "backend/sql/schema_postgres.sql").write_text("\n\n".join(out)); print("wrote schema for", len(Base.metadata.sorted_tables), "tables")
