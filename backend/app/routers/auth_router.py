"""Registration, sign-in, and recruiter demo access routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import create_access_token, get_current_user, hash_password, verify_password
from app.config import settings
from app.database import get_db
from app.models import User
from app.schemas import LoginRequest, TokenResponse, UserCreate, UserOut

router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.get("/me", response_model=UserOut)
def current_user(user: User = Depends(get_current_user)):
    """Return the authenticated user's current database profile and role."""
    return user


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Session = Depends(get_db)):
    email = str(data.email).lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(
        full_name=data.full_name.strip(),
        email=email,
        password_hash=hash_password(data.password),
        role="USER",
        visitor_type=data.visitor_type,
    )
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=409, detail="Could not create account") from None
    return TokenResponse(access_token=create_access_token(user), user=user)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    return TokenResponse(access_token=create_access_token(user), user=user)


def _demo_login(role: str, db: Session) -> TokenResponse:
    email = "demo-admin@zooverse.com" if role == "ADMIN" else "demo-user@zooverse.com"
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            full_name="Demo Admin" if role == "ADMIN" else "Demo Visitor",
            email=email,
            password_hash=hash_password("ZooVerseDemo!2026"),
            role=role,
            visitor_type="INDIAN",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return TokenResponse(access_token=create_access_token(user), user=user)


@router.post("/demo/user", response_model=TokenResponse)
def demo_user(db: Session = Depends(get_db)):
    return _demo_login("USER", db)


@router.post("/demo/admin", response_model=TokenResponse)
def demo_admin(db: Session = Depends(get_db)):
    if not settings.enable_demo_admin:
        raise HTTPException(status_code=404, detail="Demo admin login is disabled")
    return _demo_login("ADMIN", db)

