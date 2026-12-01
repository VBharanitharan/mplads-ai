import json
import pytest
from fastapi.testclient import TestClient
from app.main import app
from analytics.pipeline import run_pipeline

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        a = c.post("/api/auth/login", json={"email": "admin@mplads.test", "password": "ChangeMe!123"}).json()["token"]
        c.h = {"Authorization": f"Bearer {a}"}
        assert c.post("/api/datasets/load-simulated?seed=42", headers=c.h).status_code == 200
        assert c.post("/api/detection/run", headers=c.h).status_code == 200
        yield c

# ---------------- IoT engine ----------------
def test_iot_engine_flags_inactive_and_wrong_location_not_legit(pipe, sim):
    gt = sim["ground_truth"]; e = pipe["engine_results"]; e = e[e.engine == "iot"].set_index("work_id")
    for sc in ("iot_inactive", "iot_location_mismatch"):
        ids = gt[gt.scenario_type == sc].work_id; assert len(ids) > 0 and (e.loc[ids, "severity"] >= 0.3).all(), sc
    for sc in ("iot_maintenance_legit", "iot_connectivity_legit"):
        ids = gt[gt.scenario_type == sc].work_id; assert len(ids) > 0 and (e.loc[ids, "severity"] < 0.3).all(), sc
    normal_dev = set(sim["devices"].work_id) & set(gt[gt.scenario_type == "normal"].work_id)
    assert (e.loc[list(normal_dev), "severity"] >= 0.3).mean() < 0.02

def test_iot_not_applicable_without_device_or_before_completion(pipe, sim):
    e = pipe["engine_results"]; e = e[e.engine == "iot"].set_index("work_id")
    no_dev = set(sim["works"].work_id) - set(sim["devices"].work_id)
    assert not e.loc[list(no_dev)[:200], "applicable"].any()

def test_pipeline_runs_without_iot_data(sim):
    r = run_pipeline(sim["works"].head(200), sim["payments"], sim["progress_updates"], sim["evidence"], sim["districts"])
    iot = r["engine_results"].query("engine == 'iot'"); assert not iot.applicable.any()

def test_weights_sum_to_100(pipe): assert sum(pipe["config"]["weights"].values()) == 100

# ---------------- IoT API ----------------
def test_iot_api_and_work_detail(client):
    s = client.get("/api/iot/summary", headers=client.h).json(); assert s["devices"] > 200 and s["flagged_works"] > 10
    r = client.get("/api/iot/review?page_size=5", headers=client.h).json(); assert r["items"] and r["items"][0]["devices"][0]["series"]
    wid = r["items"][0]["work_id"]; d = client.get(f"/api/works/{wid}", headers=client.h).json()
    assert d["devices"] and any(e["engine"] == "iot" and e["severity"] >= 0.3 for e in d["engines"])
    off = client.post("/api/auth/login", json={"email": "officer.dehradun@mplads.test", "password": "ChangeMe!123"}).json()["token"]
    ro = client.get("/api/iot/review?page_size=20", headers={"Authorization": f"Bearer {off}"}).json()
    assert all(i["district"] == "Dehradun" for i in ro["items"])

# ---------------- public API ----------------
FORBIDDEN = ("score", "band", "risk", "alert", "vendor", "agency", "asset_info", "case", "dq", "data_quality", "assigned", "note", "reasons", "contributions", "evidence", "device")

def _all_keys(o, acc=None):
    acc = set() if acc is None else acc
    if isinstance(o, dict):
        for k, v in o.items(): acc.add(k.lower()); _all_keys(v, acc)
    elif isinstance(o, list):
        for v in o: _all_keys(v, acc)
    return acc

def test_public_needs_no_login_and_leaks_nothing_internal(client):
    pub = TestClient(app)    # fresh client: no token
    for path in ("/api/public/summary", "/api/public/filters", "/api/public/works?page_size=50", "/api/public/map"):
        r = pub.get(path); assert r.status_code == 200, path
        keys = _all_keys(r.json()); bad = [k for k in keys if any(f in k for f in FORBIDDEN)]
        assert not bad, (path, bad)
    wid = pub.get("/api/public/works?page_size=1").json()["items"][0]["work_id"]
    d = pub.get(f"/api/public/works/{wid}").json(); assert not [k for k in _all_keys(d) if any(f in k for f in FORBIDDEN)]
    assert "SIMULATED" in d["notice"]

def test_flagged_works_look_identical_to_others_publicly(client):
    pub = TestClient(app)
    q = client.get("/api/queue?page_size=1", headers=client.h).json()["items"][0]
    d = pub.get(f"/api/public/works/{q['work_id']}").json()
    assert set(d) <= {"work_id", "name", "category", "state", "district", "block", "sanctioned_amount", "expenditure", "progress", "status", "sanction_date",
                      "expected_completion_date", "actual_completion_date", "description", "ward", "quantity", "unit", "start_date", "latitude", "longitude", "notice", "data_as_on"}

def test_public_filters_search_and_status(client):
    pub = TestClient(app); s = pub.get("/api/public/summary").json()["totals"]
    assert s["works"] == s["completed"] + s["in_progress"] + s["not_started"]
    done = pub.get("/api/public/works?status=Completed&page_size=50").json(); assert done["total"] == s["completed"] and all(i["status"] == "Completed" for i in done["items"])
    cat = pub.get("/api/public/filters").json()["categories"][0]
    r = pub.get(f"/api/public/works?category={cat}&page_size=5").json(); assert r["total"] > 0 and all(i["category"] == cat for i in r["items"])
    assert pub.get("/api/public/works/NOPE").status_code == 404
    assert pub.get("/api/public/works?q=%27%3B+DROP+TABLE+works%3B--").status_code == 200     # injection-safe

def test_public_illustration_and_coordinates_rounded(client):
    pub = TestClient(app); img = pub.get("/api/public/illustration/Road?width=320")
    assert img.status_code == 200 and img.content[:4] == b"\x89PNG"
    pt = pub.get("/api/public/map").json()[0]; assert len(str(pt["lat"]).split(".")[-1]) <= 3

def test_upload_accepts_devices_files(client):
    import io
    w = b"work_id,name,category,district,sanctioned_amount,sanction_date\nZ1,Street lights,Street Light,Chennai,100000,2025-01-01\n"
    d = b"device_id,work_id,device_type,metric,unit,installed_on,status,status_note,latitude,longitude\nDZ1,Z1,lighting_controller,lit_hours,h,2025-03-01,active,,13.08,80.27\n"
    r = client.post("/api/datasets/upload", files={"works": ("w.csv", io.BytesIO(w), "text/csv"), "devices": ("d.csv", io.BytesIO(d), "text/csv")}, headers=client.h)
    assert r.status_code == 200, r.text
    client.post("/api/datasets/load-simulated?seed=42", headers=client.h)      # restore the full simulated dataset
