from fastapi import HTTPException
from sqlalchemy import select
from ..models import Work

def district_filter(stmt, user, col=Work.district):
    return stmt.where(col == user.district) if user.role == "district_officer" else stmt

def can_view_work(user, work) -> bool:
    return user.role in ("central_admin", "auditor") or (user.role == "district_officer" and work.district == user.district)

def can_modify_case(user, work) -> bool:
    return user.role == "central_admin" or (user.role == "district_officer" and work.district == user.district)

def assert_modify(user, work):
    if not can_modify_case(user, work): raise HTTPException(403, "You may not modify cases outside your role or district")
