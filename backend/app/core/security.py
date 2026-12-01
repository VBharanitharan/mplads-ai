import hashlib, hmac, os, datetime as dt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db

ITER = 150_000
def hash_password(pw: str) -> str:
    salt = os.urandom(16); h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, ITER)
    return f"pbkdf2${salt.hex()}${h.hex()}"
def verify_password(pw: str, stored: str) -> bool:
    try: _, salt, h = stored.split("$")
    except ValueError: return False
    return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), ITER).hex(), h)
def make_token(user) -> str:
    exp = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=settings.TOKEN_MINUTES)
    return jwt.encode({"sub": str(user.id), "role": user.role, "exp": exp}, settings.SECRET_KEY, algorithm="HS256")

bearer = HTTPBearer(auto_error=False)
def current_user(cred: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)):
    from ..models import User
    if not cred: raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    try: data = jwt.decode(cred.credentials, settings.SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError: raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    u = db.get(User, int(data["sub"]))
    if not u or not u.active: raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User inactive")
    return u

def require_roles(*roles):
    def dep(u=Depends(current_user)):
        if u.role not in roles: raise HTTPException(status.HTTP_403_FORBIDDEN, "Not permitted for your role")
        return u
    return dep
