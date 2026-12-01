import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))   # backend/ (analytics package)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))   # repo root (simulation package)
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from .core.config import settings
from .core.db import Base, engine, SessionLocal
from .core.security import hash_password
from . import models as m
from .api import auth, data, detection, works, cases, dashboard, evidence, iot, public

DEMO_DISTRICTS = ["Chennai", "Tiruvallur", "Coimbatore", "Nilgiris", "Dehradun", "Pauri Garhwal", "Nainital", "Haridwar"]

def seed():
    with SessionLocal() as db:
        if db.execute(select(m.User)).first(): return
        pw = hash_password(settings.DEMO_PASSWORD)
        db.add(m.User(name="Central Admin", email="admin@mplads.test", password_hash=pw, role="central_admin"))
        db.add(m.User(name="Audit Officer", email="auditor@mplads.test", password_hash=pw, role="auditor"))
        for d in DEMO_DISTRICTS:
            db.add(m.User(name=f"{d} Officer", email=f"officer.{d.lower().replace(' ', '')}@mplads.test", password_hash=pw, role="district_officer", district=d))
        db.commit()

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    if settings.SEED_DEMO_USERS: seed()
    yield

app = FastAPI(title="MPLADS Anomaly Detection & Investigation Support (prototype)", version="0.1.0", lifespan=lifespan,
              description="Decision-support prototype on SIMULATED data. Not integrated with eSAKSHI. Scores are review priorities, not fraud probabilities.")
app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"], allow_credentials=False)
for r in (auth, data, detection, works, cases, dashboard, evidence, iot, public): app.include_router(r.router)

@app.get("/api/health")
def health(): return {"status": "ok"}
