from datetime import timedelta
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.security import create_access_token, verify_password, get_password_hash
from app.core.config import settings
from app.models.models import User
from app.core.database import get_db
from services.supabase_customers import (
    customer_storage_status,
    get_customer_by_email,
    supabase_customers_enabled,
    upsert_customer,
)

router = APIRouter()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: str = Field(min_length=1)


def _token_for(email: str) -> str:
    return create_access_token(
        data={"sub": email, "role": "owner"},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def _user_payload(user_id: str | int, email: str, name: str, stored_in_supabase: bool) -> dict:
    return {
        "id": str(user_id),
        "email": email,
        "name": name,
        "role": "owner",
        "stored_in_supabase": stored_in_supabase,
    }


def _sync_local_user(db: Session, email: str, hashed_password: str, full_name: str) -> User:
    user = db.query(User).filter(User.email == email).first()
    if user:
        user.hashed_password = hashed_password
        user.full_name = full_name
        user.is_active = True
    else:
        user = User(
            email=email,
            hashed_password=hashed_password,
            full_name=full_name,
            is_active=True,
        )
        db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/status")
async def auth_status():
    supabase = customer_storage_status()
    return {
        "supabase": supabase,
        "customers_table": supabase.get("tables", {}).get("customers"),
    }


@router.post("/register")
async def register(request: RegisterRequest, db: Session = Depends(get_db)):
    email = str(request.email).strip().lower()
    hashed_password = get_password_hash(request.password)
    full_name = request.full_name.strip()

    if supabase_customers_enabled():
        existing_remote = get_customer_by_email(email)
        if existing_remote:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    saved = upsert_customer(email, hashed_password, full_name)
    local_user = _sync_local_user(db, email, hashed_password, full_name)
    stored_in_supabase = bool(saved)
    user_id = saved.get("id") if saved else local_user.id

    return {
        "success": True,
        "access_token": _token_for(email),
        "token_type": "bearer",
        "user": _user_payload(user_id, email, full_name, stored_in_supabase),
        "supabase_saved": stored_in_supabase,
        "supabase_connected": supabase_customers_enabled(),
    }


@router.post("/login")
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    email = str(request.email).strip().lower()
    remote = get_customer_by_email(email) if supabase_customers_enabled() else None
    local_user = db.query(User).filter(User.email == email).first()

    hashed_password = None
    full_name = email.split("@")[0]
    source = None

    if remote:
        if not verify_password(request.password, remote.get("hashed_password") or ""):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )
        if remote.get("is_active") is False:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive",
            )
        hashed_password = remote.get("hashed_password") or ""
        full_name = remote.get("full_name") or full_name
        source = "supabase"
    elif local_user:
        if not verify_password(request.password, local_user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )
        if not local_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive",
            )
        hashed_password = local_user.hashed_password
        full_name = local_user.full_name or full_name
        source = "local"
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    saved = upsert_customer(email, hashed_password, full_name, update_last_login=True)
    local_user = _sync_local_user(db, email, hashed_password, full_name)
    # A remote lookup proves the user existed in Supabase, but only a
    # successful upsert confirms that the login timestamp was persisted.
    stored_in_supabase = bool(saved)
    user_id = (saved or remote or {}).get("id") if stored_in_supabase else local_user.id

    return {
        "access_token": _token_for(email),
        "token_type": "bearer",
        "user": _user_payload(user_id, email, full_name, stored_in_supabase),
        "supabase_saved": stored_in_supabase,
        "supabase_connected": supabase_customers_enabled(),
    }


@router.post("/logout")
async def logout():
    return {"success": True}
