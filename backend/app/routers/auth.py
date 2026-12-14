from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
import os
import re
import secrets

from app.database import get_db
from app.models import User
from app.schemas import UserCreate, UserOut, Token, UserLogin, GoogleLogin
from app.auth import (
    get_password_hash,
    authenticate_user,
    create_access_token,
    get_user_by_email,
    get_user_by_username,
    get_current_active_user,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")


def _make_username_from_email(email: str, db: Session) -> str:
    base = re.sub(r"[^a-z0-9]", "", email.split("@")[0].lower())[:20] or "user"
    candidate = base
    i = 1
    while get_user_by_username(db, candidate):
        candidate = f"{base}{i}"
        i += 1
    return candidate


@router.post("/signup", response_model=Token, status_code=status.HTTP_201_CREATED)
def signup(payload: UserCreate, db: Session = Depends(get_db)):
    if get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if get_user_by_username(db, payload.username):
        raise HTTPException(status_code=400, detail="Username already taken")

    user = User(
        email=payload.email.lower().strip(),
        username=payload.username.strip(),
        hashed_password=get_password_hash(payload.password),
        full_name=payload.full_name,
        auth_provider="local",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return Token(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.username.lower().strip(), form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return Token(access_token=token, user=UserOut.model_validate(user))


@router.post("/login/json", response_model=Token)
def login_json(payload: UserLogin, db: Session = Depends(get_db)):
    user = authenticate_user(db, payload.email.lower().strip(), payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not user.hashed_password:
        raise HTTPException(
            status_code=400,
            detail="This account uses Google Sign-In. Please continue with Google.",
        )
    token = create_access_token(data={"sub": user.email})
    return Token(access_token=token, user=UserOut.model_validate(user))


@router.post("/google", response_model=Token)
def google_login(payload: GoogleLogin, db: Session = Depends(get_db)):
    """Verify Google ID token and create / login user."""
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=503,
            detail="Google Sign-In is not configured. Set GOOGLE_CLIENT_ID on the server.",
        )
    try:
        info = id_token.verify_oauth2_token(
            payload.credential,
            google_requests.Request(),
            GOOGLE_CLIENT_ID,
        )
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid Google token: {e}")

    if info.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
        raise HTTPException(status_code=401, detail="Invalid token issuer")

    email = (info.get("email") or "").lower().strip()
    if not email or not info.get("email_verified"):
        raise HTTPException(status_code=400, detail="Google account email not verified")

    google_id = info.get("sub")
    full_name = info.get("name")
    avatar = info.get("picture")

    user = get_user_by_email(db, email)
    if user:
        # Link Google if existing local account
        if not user.google_id:
            user.google_id = google_id
            user.auth_provider = user.auth_provider or "google"
            if avatar and not user.avatar_url:
                user.avatar_url = avatar
            if full_name and not user.full_name:
                user.full_name = full_name
            db.commit()
            db.refresh(user)
    else:
        username = _make_username_from_email(email, db)
        user = User(
            email=email,
            username=username,
            hashed_password=None,
            full_name=full_name,
            google_id=google_id,
            auth_provider="google",
            avatar_url=avatar,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return Token(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_active_user)):
    return current_user


@router.get("/google-client-id")
def google_client_id():
    """Frontend needs the client ID to render the Google button."""
    return {"client_id": GOOGLE_CLIENT_ID or None}
