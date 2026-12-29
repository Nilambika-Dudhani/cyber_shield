
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import Session

from database import Base, get_db
from security import hash_password, verify_password, create_access_token, verify_access_token
from modules.login_monitoring import is_login_blocked, record_failed_login


router = APIRouter(prefix="/auth", tags=["Authentication"])

security_scheme = HTTPBearer()


# Database model
class AuthUser(Base):
    __tablename__ = "cs_auth_users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


# Request schemas
class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# User registration
@router.post("/register")
def register_user(data: RegisterRequest, db: Session = Depends(get_db)):

    existing_user = db.query(AuthUser).filter(
        AuthUser.email == data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email is already registered"
        )

    new_user = AuthUser(
        name=data.name,
        email=data.email,
        hashed_password=hash_password(data.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User registered successfully",
        "user_id": new_user.id,
        "name": new_user.name,
        "email": new_user.email
    }


# User login
@router.post("/login")
def login_user(
    data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db)
):

    ip_address = request.client.host if request.client else "unknown"

    # Check temporary restriction
    if is_login_blocked(db, data.email, ip_address):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts. Try again later."
        )

    user = db.query(AuthUser).filter(
        AuthUser.email == data.email
    ).first()

    # Record unsuccessful login
    if not user or not verify_password(
        data.password, user.hashed_password
    ):
        record_failed_login(db, data.email, ip_address)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    token = create_access_token({"sub": user.email})

    return {
        "message": "Login successful",
        "access_token": token,
        "token_type": "bearer"
    }


# Get currently logged-in user
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: Session = Depends(get_db)
):

    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = verify_access_token(credentials.credentials)
        email: Optional[str] = payload.get("sub")

        if email is None:
            raise credentials_error

    except JWTError:
        raise credentials_error

    user = db.query(AuthUser).filter(
        AuthUser.email == email
    ).first()

    if user is None:
        raise credentials_error

    return user


# View logged-in user's profile
@router.get("/me")
def get_my_profile(
    current_user: AuthUser = Depends(get_current_user)
):

    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email
    }
