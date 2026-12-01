import io
import pytest
from fastapi.testclient import TestClient
from simulation.render import phash_of, hamming, render_png, dhash, draw_scene
from app.main import app

def test_renderer_deterministic_and_variant_close():
    assert render_png("k", "Road") == render_png("k", "Road")
    assert phash_of("k", "School") == phash_of("k", "School")
    assert hamming(phash_of("k", "School"), phash_of("k", "School", 1)) <= 28
    assert hamming(phash_of("a", "School"), phash_of("b", "School")) > 28
    assert render_png("k", "Road")[:8] == b"\x89PNG\r\n\x1a\n"

def test_distinct_photos_do_not_collide_in_dataset(sim):
    ev = sim["evidence"]; first = ev.drop_duplicates("image_key")
    hs = [int(h, 16) for h in first.phash.head(800)]
    close = sum(1 for i in range(len(hs)) for j in range(i + 1, len(hs)) if bin(hs[i] ^ hs[j]).count("1") <= 28)
    assert close == 0

def test_engine_finds_reused_edited_and_far_photos(pipe, sim):
    gt = sim["ground_truth"]; er = pipe["engine_results"]; e = er[er.engine == "evidence"].set_index("work_id")
    edited = gt[gt.note.str.contains("edited copy", na=False)].work_id
    assert len(edited) > 0 and (e.loc[edited, "severity"] >= 0.7).all()
    assert all(any(m["kind"] == "near_identical" for m in e.loc[w, "evidence"]["matches"]) for w in edited)   # caught by picture, not file hash
    far = gt[gt.scenario_type == "photo_location_mismatch"].work_id
    assert (e.loc[far, "severity"] >= 0.5).all()
    normal = gt[gt.scenario_type == "normal"].work_id
    assert (e.loc[normal, "severity"] >= 0.3).mean() < 0.01

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        a = c.post("/api/auth/login", json={"email": "admin@mplads.test", "password": "ChangeMe!123"}).json()["token"]
        h = {"Authorization": f"Bearer {a}"}
        assert c.post("/api/datasets/load-simulated?seed=42", headers=h).status_code == 200
        assert c.post("/api/detection/run", headers=h).status_code == 200
        c.h = h; yield c

def test_review_list_image_and_scope(client):
    r = client.get("/api/evidence/review?page_size=30", headers=client.h).json()
    assert r["total"] >= 30 and all(x["photos"] for x in r["items"])
    pic = next(p for x in r["items"] for p in x["photos"] if p["matches"])
    img = client.get(f"/api/evidence/{pic['id']}/image?width=320", headers=client.h)
    assert img.status_code == 200 and img.headers["content-type"] == "image/png" and img.content[:4] == b"\x89PNG"
    assert client.get(f"/api/evidence/{pic['id']}/image").status_code == 401
    # a district officer must not fetch another district's photo, and sees other districts' matches masked
    work = next(x for x in r["items"] if pic in x["photos"])
    users = {u["district"]: u for u in client.get("/api/auth/users", headers=client.h).json() if u["role"] == "district_officer"}
    other = next(d for d in users if d != work["district"])
    tok = client.post("/api/auth/login", json={"email": f"officer.{other.lower().replace(' ', '')}@mplads.test", "password": "ChangeMe!123"}).json()["token"]
    assert client.get(f"/api/evidence/{pic['id']}/image", headers={"Authorization": f"Bearer {tok}"}).status_code == 404

def test_case_has_plain_language_explanations(client):
    q = client.get("/api/queue?page_size=1", headers=client.h).json()["items"][0]
    c = client.get(f"/api/cases/{q['case_id']}", headers=client.h).json()
    ex = c["explanations"]; assert ex and all(k in ex[0] for k in ("title", "meaning", "found", "innocent", "check", "level_label"))
