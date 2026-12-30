
from datetime import datetime, timezone, timedelta
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import Session

from database import Base, get_db

router = APIRouter(tags=["Account Activity and Session Monitoring"])


# Database Model 1: Account Activity

class AccountActivity(Base):
    __tablename__ = "account_activities"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(150), nullable=False, index=True)
    activity_type = Column(String(100), nullable=False)
    description = Column(String(255), nullable=True)
    source_ip = Column(String(45), nullable=True)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


# Database Model 2: User Sessions

class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, nullable=False)
    username = Column(String(150), nullable=False, index=True)
    source_ip = Column(String(45), nullable=True)

    status = Column(String(30), default="Active")

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    expires_at = Column(DateTime, nullable=False)

    ended_at = Column(DateTime, nullable=True)


# Request Schemas

class ActivityCreate(BaseModel):
    username: str = Field(min_length=2, max_length=150)
    activity_type: str = Field(min_length=2, max_length=100)
    description: str | None = None
    source_ip: str | None = None


class SessionCreate(BaseModel):
    username: str = Field(min_length=2, max_length=150)
    source_ip: str | None = None


class SessionEnd(BaseModel):
    session_id: str


# API 1: Record Account Activity

@router.post("/account/activity", status_code=201)
def record_activity(
    data: ActivityCreate,
    db: Session = Depends(get_db)
):

    activity = AccountActivity(
        username=data.username,
        activity_type=data.activity_type,
        description=data.description,
        source_ip=data.source_ip
    )

    db.add(activity)
    db.commit()
    db.refresh(activity)

    return {
        "message": "Account activity recorded",
        "activity_id": activity.id
    }


# API 2: Start a User Session

@router.post("/account/sessions/start", status_code=201)
def start_session(
    data: SessionCreate,
    db: Session = Depends(get_db)
):

    current_time = datetime.now(timezone.utc)

    # Expire old sessions before checking active sessions
    expired_sessions = db.query(UserSession).filter(
        UserSession.username == data.username,
        UserSession.status == "Active",
        UserSession.expires_at <= current_time
    ).all()

    for session in expired_sessions:
        session.status = "Expired"

    # Check existing active sessions
    active_count = db.query(UserSession).filter(
        UserSession.username == data.username,
        UserSession.status == "Active",
        UserSession.expires_at > current_time
    ).count()

    session_id = str(uuid.uuid4())

    new_session = UserSession(
        session_id=session_id,
        username=data.username,
        source_ip=data.source_ip,
        status="Active",
        expires_at=current_time + timedelta(minutes=30)
    )

    db.add(new_session)

    db.add(AccountActivity(
        username=data.username,
        activity_type="Login",
        description="User session started",
        source_ip=data.source_ip
    ))

    db.commit()
    db.refresh(new_session)

    return {
        "message": "Session created successfully",
        "session_id": session_id,
        "status": "Active",
        "expires_at": new_session.expires_at,
        "multiple_sessions_detected": active_count > 0,
        "existing_active_sessions": active_count
    }


# API 3: View Active Sessions

@router.get("/account/sessions/active")
def view_active_sessions(
    username: str,
    db: Session = Depends(get_db)
):

    current_time = datetime.now(timezone.utc)

    sessions = db.query(UserSession).filter(
        UserSession.username == username,
        UserSession.status == "Active",
        UserSession.expires_at > current_time
    ).all()

    return {
        "username": username,
        "active_sessions": len(sessions),
        "sessions": sessions
    }


# API 4: End a User Session

@router.post("/account/sessions/end")
def end_session(
    data: SessionEnd,
    db: Session = Depends(get_db)
):

    session = db.query(UserSession).filter(
        UserSession.session_id == data.session_id
    ).first()

    if not session:
        raise HTTPException(404, "Session not found")

    if session.status != "Active":
        raise HTTPException(400, "Session is already inactive")

    session.status = "Ended"
    session.ended_at = datetime.now(timezone.utc)

    db.add(AccountActivity(
        username=session.username,
        activity_type="Logout",
        description="User session ended",
        source_ip=session.source_ip
    ))

    db.commit()

    return {
        "message": "Session ended successfully",
        "session_id": session.session_id
    }


# API 5: View Session History

@router.get("/account/sessions/history")
def session_history(
    username: str,
    db: Session = Depends(get_db)
):

    sessions = db.query(UserSession).filter(
        UserSession.username == username
    ).order_by(UserSession.id.desc()).all()

    return {
        "username": username,
        "total_sessions": len(sessions),
        "history": sessions
    }


# API 6: View Account Activity History

@router.get("/account/activity/history")
def activity_history(
    username: str,
    db: Session = Depends(get_db)
):

    activities = db.query(AccountActivity).filter(
        AccountActivity.username == username
    ).order_by(AccountActivity.id.desc()).all()

    return {
        "username": username,
        "total_activities": len(activities),
        "activities": activities
    }


# API 7: Expire Old Sessions

@router.post("/account/sessions/expire")
def expire_sessions(db: Session = Depends(get_db)):

    current_time = datetime.now(timezone.utc)

    expired_sessions = db.query(UserSession).filter(
        UserSession.status == "Active",
        UserSession.expires_at <= current_time
    ).all()

    for session in expired_sessions:
        session.status = "Expired"

    db.commit()

    return {
        "message": "Expired sessions updated",
        "expired_count": len(expired_sessions)
    }
