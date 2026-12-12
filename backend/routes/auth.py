import hashlib
import os
import secrets
import smtplib
from email.message import EmailMessage
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from models import User

router = APIRouter(prefix="/api/auth", tags=["Auth"])


def _hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return f"{salt.hex()}:{dk.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    if ":" not in stored:
        return False
    salt_hex, hash_hex = stored.split(":", 1)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 100_000)
    return secrets.compare_digest(dk.hex(), hash_hex)


def _send_reset_email(to_email: str, code: str) -> bool:
    smtp_host = settings.smtp_host.strip()
    smtp_port = settings.smtp_port
    smtp_user = settings.smtp_user.strip()
    smtp_pass = settings.smtp_pass.strip()
    if not smtp_host or not smtp_user or not smtp_pass:
        return False

    msg = EmailMessage()
    msg["Subject"] = "Statlix Password Reset Code"
    msg["From"] = smtp_user
    msg["To"] = to_email
    msg.set_content(f"Your Statlix password reset code is: {code}")

    with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)
    return True


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2)
    email: str = Field(..., min_length=4)
    phone: str = Field(..., min_length=4)
    password: str = Field(..., min_length=6)


class LoginRequest(BaseModel):
    email: str
    password: str


class ForgotPasswordRequest(BaseModel):
    email: str
    phone_last4: str = Field(..., min_length=4, max_length=4)


class ResetPasswordRequest(BaseModel):
    email: str
    code: str
    new_password: str = Field(..., min_length=6)


@router.post("/register")
async def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email is already registered.")

    user = User(
        id=f"usr-{uuid.uuid4().hex[:12]}",
        name=payload.name.strip(),
        email=email,
        phone="".join(ch for ch in payload.phone if ch.isdigit()),
        password_hash=_hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    return {"user": {"id": user.id, "name": user.name, "email": user.email}}


@router.post("/login")
async def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not _verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return {"user": {"id": user.id, "name": user.name, "email": user.email}}


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="No account found with that email.")

    if len(user.phone) < 4 or user.phone[-4:] != payload.phone_last4.strip():
        raise HTTPException(status_code=400, detail="Last 4 digits of mobile number do not match.")

    code = f"{secrets.randbelow(900000) + 100000}"
    user.reset_code = code
    db.commit()

    return {
        "message": f"Phone verified! Your OTP is: {code}",
        "otp": code,
    }


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not user.reset_code or not secrets.compare_digest(user.reset_code, payload.code.strip()):
        raise HTTPException(status_code=400, detail="Invalid or expired reset code.")

    user.password_hash = _hash_password(payload.new_password)
    user.reset_code = None
    db.commit()
    return {"message": "Password updated successfully. You can now log in."}
