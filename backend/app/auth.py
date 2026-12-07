import logging
import os
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from jwt.exceptions import InvalidTokenError
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func

from backend.app.db import get_db
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from backend.app.models import User

logger = logging.getLogger("smart_travel")
password_hash = PasswordHash.recommended()
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_password(password: str) -> str:
    """Genera el hash que guardaremos al registrar un usuario."""
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """Comprueba una contraseña contra su hash."""
    return password_hash.verify(password, hashed_password)


def authenticate_user(db: Session, email: str, password: str):
    """Devuelve el usuario si las credenciales son correctas."""
    normalized_email = normalize_email(email)
    user = (
        db.query(User)
        .filter(func.lower(User.email) == normalized_email)
        .first()
    )

    if user is None:
        return None

    if not verify_password(password, user.hashed_password):
        return None

    return user

SECRET_KEY = os.environ.get("JWT_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("Falta configurar la variable JWT_SECRET_KEY")

ALGORITHM = "HS256"
TOKEN_MINUTES = 30

router = APIRouter(tags=["Autenticación"])
bearer = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str


class UserResponse(BaseModel):
    id: int
    email: str


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    email = normalize_email(data.email)

    if not EMAIL_PATTERN.fullmatch(email):
        logger.warning("Registro rechazado | motivo=correo_invalido")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El correo electrónico no tiene un formato válido.",
        )

    if len(data.password) < 8:
        logger.warning("Registro rechazado | motivo=contrasena_corta")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La contraseña debe tener al menos 8 caracteres.",
        )

    existing_user = (
        db.query(User)
        .filter(func.lower(User.email) == email)
        .first()
    )
    if existing_user is not None:
        logger.info("Registro rechazado | motivo=correo_duplicado")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una cuenta con este correo.",
        )

    user = User(
        email=email,
        hashed_password=hash_password(data.password),
    )
    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.info("Registro rechazado | motivo=conflicto_correo_unico")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una cuenta con este correo.",
        )

    db.refresh(user)
    logger.info("Registro completado")
    return user


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, data.email, data.password)

    if user is None:
        logger.warning("Inicio de sesion rechazado | motivo=credenciales_invalidas")
        raise HTTPException(
            status_code=401,
            detail="Correo o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = jwt.encode(
        {
            "sub": str(user.id),
            "exp": datetime.now(timezone.utc)
            + timedelta(minutes=TOKEN_MINUTES),
        },
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    logger.info("Inicio de sesion correcto")
    return {
        "access_token": token,
        "token_type": "bearer",
    }


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
    db: Session = Depends(get_db),
):
    error = HTTPException(
        status_code=401,
        detail="Debes iniciar sesión de nuevo",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        logger.warning("Validacion de sesion rechazada | motivo=token_ausente")
        raise error

    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        user_id = int(payload["sub"])
    except (InvalidTokenError, ValueError, TypeError):
        logger.warning("Validacion de sesion rechazada | motivo=token_invalido")
        raise error

    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        logger.warning("Validacion de sesion rechazada | motivo=usuario_inexistente")
        raise error

    return user


@router.get("/me", response_model=UserResponse)
def get_profile(user: User = Depends(get_current_user)):
    return {
        "id": user.id,
        "email": user.email,
    }