-- MPLADS prototype schema (PostgreSQL). Generated from backend/app/models.py by backend/scripts/export_schema.py

CREATE TABLE audit_log (
	id SERIAL NOT NULL, 
	ts VARCHAR(40) NOT NULL, 
	actor VARCHAR(160) NOT NULL, 
	action VARCHAR(60) NOT NULL, 
	entity VARCHAR(40) NOT NULL, 
	entity_id VARCHAR(60) NOT NULL, 
	payload JSON NOT NULL, 
	prev_hash VARCHAR(64) NOT NULL, 
	hash VARCHAR(64) NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_audit_log_entity_id ON audit_log (entity_id);

CREATE TABLE data_quality_scores (
	work_id VARCHAR(40) NOT NULL, 
	completeness FLOAT NOT NULL, 
	validity FLOAT NOT NULL, 
	dq_score FLOAT NOT NULL, 
	PRIMARY KEY (work_id)
);

CREATE TABLE districts (
	district VARCHAR(80) NOT NULL, 
	state VARCHAR(80) NOT NULL, 
	latitude FLOAT NOT NULL, 
	longitude FLOAT NOT NULL, 
	radius_km FLOAT NOT NULL, 
	PRIMARY KEY (district)
);

CREATE TABLE evaluation_results (
	id SERIAL NOT NULL, 
	run_id INTEGER NOT NULL, 
	dataset_label VARCHAR(80) NOT NULL, 
	result JSON NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE model_configs (
	id SERIAL NOT NULL, 
	version VARCHAR(40) NOT NULL, 
	config JSON NOT NULL, 
	active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

-- SIMULATION ONLY (never read by detection code; do not load in production)

CREATE TABLE sim_ground_truth (
	work_id VARCHAR(40) NOT NULL, 
	scenario_type VARCHAR(40) NOT NULL, 
	group_id VARCHAR(40), 
	is_anomaly BOOLEAN NOT NULL, 
	is_legit_unusual BOOLEAN NOT NULL, 
	note VARCHAR(200), 
	PRIMARY KEY (work_id)
);

CREATE TABLE users (
	id SERIAL NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	email VARCHAR(160) NOT NULL, 
	password_hash VARCHAR(300) NOT NULL, 
	role VARCHAR(30) NOT NULL, 
	district VARCHAR(80), 
	active BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (email)
);

CREATE TABLE validation_issues (
	id SERIAL NOT NULL, 
	upload_id INTEGER NOT NULL, 
	work_id VARCHAR(40) NOT NULL, 
	field VARCHAR(60), 
	rule_code VARCHAR(50) NOT NULL, 
	severity VARCHAR(10) NOT NULL, 
	message VARCHAR(300) NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_validation_issues_upload_id ON validation_issues (upload_id);

CREATE INDEX ix_validation_issues_work_id ON validation_issues (work_id);

CREATE TABLE works (
	work_id VARCHAR(40) NOT NULL, 
	name VARCHAR(300), 
	description TEXT, 
	category VARCHAR(80), 
	state VARCHAR(80), 
	district VARCHAR(80), 
	block VARCHAR(80), 
	ward VARCHAR(20), 
	terrain VARCHAR(20), 
	latitude FLOAT, 
	longitude FLOAT, 
	agency VARCHAR(40), 
	vendor_id VARCHAR(40), 
	estimated_amount FLOAT, 
	sanctioned_amount FLOAT, 
	expenditure FLOAT, 
	quantity FLOAT, 
	unit VARCHAR(20), 
	recommendation_date DATE, 
	sanction_date DATE, 
	start_date DATE, 
	expected_completion_date DATE, 
	actual_completion_date DATE, 
	physical_progress FLOAT, 
	completion_certificate BOOLEAN, 
	asset_info JSON, 
	data_source VARCHAR(40) NOT NULL, 
	upload_id INTEGER, 
	PRIMARY KEY (work_id)
);

CREATE INDEX ix_works_category ON works (category);

CREATE INDEX ix_works_district ON works (district);

CREATE TABLE dataset_uploads (
	id SERIAL NOT NULL, 
	filename VARCHAR(200) NOT NULL, 
	source VARCHAR(40) NOT NULL, 
	uploaded_by INTEGER, 
	row_count INTEGER NOT NULL, 
	summary JSON NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(uploaded_by) REFERENCES users (id)
);

CREATE TABLE detection_runs (
	id SERIAL NOT NULL, 
	config_id INTEGER NOT NULL, 
	config_snapshot JSON NOT NULL, 
	data_checksum VARCHAR(40) NOT NULL, 
	code_version VARCHAR(40) NOT NULL, 
	n_works INTEGER NOT NULL, 
	started_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	triggered_by INTEGER, 
	PRIMARY KEY (id), 
	FOREIGN KEY(config_id) REFERENCES model_configs (id)
);

CREATE TABLE evidence (
	id SERIAL NOT NULL, 
	work_id VARCHAR(40) NOT NULL, 
	type VARCHAR(30), 
	file_ref VARCHAR(300), 
	sha256 VARCHAR(64), 
	captured_at TIMESTAMP WITHOUT TIME ZONE, 
	latitude FLOAT, 
	longitude FLOAT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(work_id) REFERENCES works (work_id)
);

CREATE INDEX ix_evidence_sha256 ON evidence (sha256);

CREATE INDEX ix_evidence_work_id ON evidence (work_id);

CREATE TABLE payments (
	id SERIAL NOT NULL, 
	work_id VARCHAR(40) NOT NULL, 
	amount FLOAT NOT NULL, 
	paid_on DATE, 
	payment_type VARCHAR(30), 
	remarks VARCHAR(300), 
	PRIMARY KEY (id), 
	FOREIGN KEY(work_id) REFERENCES works (work_id)
);

CREATE INDEX ix_payments_work_id ON payments (work_id);

CREATE TABLE progress_updates (
	id SERIAL NOT NULL, 
	work_id VARCHAR(40) NOT NULL, 
	updated_on DATE, 
	progress_pct FLOAT, 
	remarks VARCHAR(300), 
	PRIMARY KEY (id), 
	FOREIGN KEY(work_id) REFERENCES works (work_id)
);

CREATE INDEX ix_progress_updates_work_id ON progress_updates (work_id);

CREATE TABLE engine_results (
	id SERIAL NOT NULL, 
	run_id INTEGER NOT NULL, 
	work_id VARCHAR(40) NOT NULL, 
	engine VARCHAR(20) NOT NULL, 
	applicable BOOLEAN NOT NULL, 
	severity FLOAT NOT NULL, 
	confidence FLOAT NOT NULL, 
	reasons JSON NOT NULL, 
	evidence JSON NOT NULL, 
	comparison_group JSON, 
	PRIMARY KEY (id), 
	FOREIGN KEY(run_id) REFERENCES detection_runs (id)
);

CREATE INDEX ix_engine_run_work ON engine_results (run_id, work_id);

CREATE TABLE risk_assessments (
	id SERIAL NOT NULL, 
	run_id INTEGER NOT NULL, 
	work_id VARCHAR(40) NOT NULL, 
	score FLOAT NOT NULL, 
	band VARCHAR(10) NOT NULL, 
	alert BOOLEAN NOT NULL, 
	coverage FLOAT NOT NULL, 
	reliability FLOAT, 
	contributions JSON NOT NULL, 
	reasons JSON NOT NULL, 
	not_evaluable JSON NOT NULL, 
	data_quality_at_time FLOAT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(run_id) REFERENCES detection_runs (id)
);

CREATE INDEX ix_ra_run_score ON risk_assessments (run_id, score);

CREATE INDEX ix_ra_run_work ON risk_assessments (run_id, work_id);

CREATE TABLE cases (
	id SERIAL NOT NULL, 
	work_id VARCHAR(40) NOT NULL, 
	assessment_id INTEGER NOT NULL, 
	alert_snapshot JSON NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	assigned_to INTEGER, 
	outcome_reason TEXT, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	closed_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(work_id) REFERENCES works (work_id), 
	FOREIGN KEY(assessment_id) REFERENCES risk_assessments (id), 
	FOREIGN KEY(assigned_to) REFERENCES users (id)
);

CREATE INDEX ix_cases_status ON cases (status);

CREATE INDEX ix_cases_work_id ON cases (work_id);

CREATE TABLE case_notes (
	id SERIAL NOT NULL, 
	case_id INTEGER NOT NULL, 
	author_id INTEGER NOT NULL, 
	body TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(case_id) REFERENCES cases (id), 
	FOREIGN KEY(author_id) REFERENCES users (id)
);

CREATE INDEX ix_case_notes_case_id ON case_notes (case_id);

CREATE TABLE review_feedback (
	id SERIAL NOT NULL, 
	case_id INTEGER NOT NULL, 
	label VARCHAR(30) NOT NULL, 
	reviewer_id INTEGER NOT NULL, 
	second_reviewer_id INTEGER, 
	validated BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(case_id) REFERENCES cases (id), 
	FOREIGN KEY(reviewer_id) REFERENCES users (id), 
	FOREIGN KEY(second_reviewer_id) REFERENCES users (id)
);

-- Append-only enforcement for audit_log (defence in depth on top of the ORM guard and the hash chain):
-- REVOKE UPDATE, DELETE, TRUNCATE ON audit_log FROM app_user;   -- replace app_user with the API's DB role
-- CREATE FUNCTION audit_log_immutable() RETURNS trigger AS $$ BEGIN RAISE EXCEPTION 'audit_log is append-only'; END; $$ LANGUAGE plpgsql;
-- CREATE TRIGGER audit_log_no_change BEFORE UPDATE OR DELETE ON audit_log FOR EACH ROW EXECUTE FUNCTION audit_log_immutable();