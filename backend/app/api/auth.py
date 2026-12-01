from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..core.db import get_db
from ..core.security import verify_password, make_token, current_user
from ..models import User
from ..services import audit

router = APIRouter(prefix="/api/auth", tags=["auth"])
class Login(BaseModel): email: str; password: str

@router.post("/login")
def login(b: Login, db: Session = Depends(get_db)):
    u = db.execute(select(User).where(User.email == b.email.lower().strip())).scalar_one_or_none()
    if not u or not u.active or not verify_password(b.password, u.password_hash):
        audit.log(db, b.email[:100], "login_failed", "user", "-", {}); db.commit()
        raise HTTPException(401, "Invalid credentials")
    audit.log(db, u.email, "login", "user", u.id, {}); db.commit()
    return {"token": make_token(u), "user": {"id": u.id, "name": u.name, "email": u.email, "role": u.role, "district": u.district}}

@router.get("/me")
def me(u=Depends(current_user)):
    return {"id": u.id, "name": u.name, "email": u.email, "role": u.role, "district": u.district}

@router.get("/users")
def users(u=Depends(current_user), db: Session = Depends(get_db)):
    q = select(User).where(User.active == True, User.role.in_(["district_officer", "central_admin"]))  # noqa: E712
    if u.role == "district_officer": q = q.where((User.district == u.district) | (User.role == "central_admin"))
    return [{"id": x.id, "name": x.name, "role": x.role, "district": x.district} for x in db.execute(q).scalars()]
