from datetime import timedelta
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.core.security import create_access_token
from app.core.config import settings

router = APIRouter()


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/login")
async def login(request: LoginRequest):
    # Accept demo credentials for smoke testing and local development
    if (request.email != "demo@example.com" or request.password != "demo123") and \
       (request.email != "admin@example.com" or request.password != "password"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    user = {
        "id": "user-1",
        "email": request.email,
        "name": "Demo User" if "demo" in request.email else "Startup Founder",
        "role": "owner",
    }

    token = create_access_token(
        data={"sub": request.email, "role": user["role"]},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user,
    }


@router.post("/logout")
async def logout():
    return {"success": True}
