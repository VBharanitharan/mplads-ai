import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c: yield c

def tok(c, email, pw="ChangeMe!123"):
    r = c.post("/api/auth/login", json={"email": email, "password": pw}); assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}

@pytest.fixture(scope="module")
def admin(client): return tok(client, "admin@mplads.test")

def test_auth_required_and_bad_login(client):
    assert client.get("/api/works").status_code == 401
    assert client.post("/api/auth/login", json={"email": "admin@mplads.test", "password": "wrong"}).status_code == 401

def test_load_and_run(client, admin):
    assert client.post("/api/datasets/load-simulated", headers=tok(client, "auditor@mplads.test")).status_code == 403
    r = client.post("/api/datasets/load-simulated?seed=42", headers=admin); assert r.status_code == 200 and r.json()["label"] == "SIMULATED DATA"
    r = client.post("/api/detection/run", headers=admin); assert r.status_code == 200, r.text
    assert r.json()["new_cases"] > 100

def test_queue_scoping_and_detail(client, admin):
    q = client.get("/api/queue?page_size=5", headers=admin).json(); assert q["total"] > 100 and q["items"][0]["score"] >= q["items"][-1]["score"]
    off = tok(client, "officer.chennai@mplads.test")
    qo = client.get("/api/queue?page_size=100", headers=off).json()
    assert 0 < qo["total"] < q["total"] and all(i["district"] == "Chennai" for i in qo["items"])
    other = next(i for i in q["items"] + client.get("/api/queue?district=Dehradun", headers=admin).json()["items"] if i["district"] != "Chennai")
    assert client.get(f"/api/cases/{other['case_id']}", headers=off).status_code == 404
    assert client.get(f"/api/works/{other['work_id']}", headers=off).status_code == 404
    d = client.get(f"/api/works/{q['items'][0]['work_id']}", headers=admin).json()
    assert d["assessment"]["contributions"] and "not probabilities" in d["disclaimer"]

def test_case_workflow_audit_and_feedback(client, admin):
    off = tok(client, "officer.chennai@mplads.test"); aud = tok(client, "auditor@mplads.test")
    c = client.get("/api/queue?district=Chennai&status=pending_assignment&page_size=1", headers=off).json()["items"][0]; cid = c["case_id"]
    assert client.post(f"/api/cases/{cid}/status", json={"status": "under_review"}, headers=off).status_code == 409   # illegal jump
    assert client.post(f"/api/cases/{cid}/status", json={"status": "assigned"}, headers=aud).status_code == 403
    me = client.get("/api/auth/me", headers=off).json()
    assert client.post(f"/api/cases/{cid}/assign", json={"user_id": me["id"]}, headers=off).status_code == 200
    assert client.post(f"/api/cases/{cid}/status", json={"status": "under_review"}, headers=off).status_code == 200
    assert client.post(f"/api/cases/{cid}/status", json={"status": "false_positive"}, headers=off).status_code == 422   # reason needed
    assert client.post(f"/api/cases/{cid}/notes", json={"body": "Checked MB entries"}, headers=off).status_code == 200
    assert client.post(f"/api/cases/{cid}/status", json={"status": "false_positive", "note": "Documented phased work"}, headers=off).status_code == 200
    assert client.post(f"/api/cases/{cid}/feedback/confirm", headers=aud).json()["validated"] is True
    det = client.get(f"/api/cases/{cid}", headers=off).json()
    assert [h["action"] for h in det["history"]][:1] == ["alert_created"] and "status_changed" in [h["action"] for h in det["history"]]
    assert det["alert_snapshot"]["score"] == c["score"]       # original alert context preserved
    assert client.get("/api/audit/verify", headers=aud).json()["valid"] is True

def test_rerun_keeps_snapshot_and_no_duplicate_cases(client, admin):
    before = client.get("/api/queue?page_size=1", headers=admin).json()["total"]
    r = client.post("/api/detection/run", headers=admin).json()
    after = client.get("/api/queue?page_size=1", headers=admin).json()["total"]
    assert after == before + r["new_cases"] and r["new_cases"] < 5   # only the closed-out case may be re-opened

def test_dashboard_dq_evaluation_config(client, admin):
    d = client.get("/api/dashboard/metrics", headers=admin).json(); assert d["totals"]["works"] > 1400 and d["data_source"] == "simulated"
    assert client.get("/api/data-quality/summary", headers=admin).json()["summary"]["n_issues"] > 0
    ev = client.get("/api/evaluation/latest", headers=tok(client, "auditor@mplads.test")).json(); assert "SYNTHETIC" in ev["label"]
    assert client.put("/api/detection/config", json={"weights": {"cost": 90}}, headers=admin).status_code == 422
    assert client.put("/api/detection/config", json={"correlation_discount": 0.5}, headers=admin).status_code == 200

def test_upload_csv(client, admin):
    import io
    csv = b"work_id,name,category,district,sanctioned_amount,sanction_date\nX1,Test road,Road,Chennai,100000,2025-01-01\nX2,,Road,Chennai,-5,not-a-date\n"
    r = client.post("/api/datasets/upload", files={"works": ("w.csv", io.BytesIO(csv), "text/csv")}, headers=admin)
    assert r.status_code == 200, r.text
    rules = {x["rule_code"] for x in r.json()["validation"]["issues_by_rule"]}
    assert {"MISSING_REQUIRED", "NEGATIVE_AMOUNT", "INVALID_DATE"} <= rules
    assert client.post("/api/datasets/upload", files={"works": ("w.txt", io.BytesIO(b"x"), "text/plain")}, headers=admin).status_code == 400
