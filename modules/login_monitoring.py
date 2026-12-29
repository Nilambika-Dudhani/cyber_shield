
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.orm import Session

from database import Base, get_db


router = APIRouter(tags=["Login Monitoring"])


# Configuration
MAX_FAILED_ATTEMPTS = 5
TIME_WINDOW_MINUTES = 10
LOCK_DURATION_MINUTES = 15


# Database model: stores failed login attempts
class LoginAttempt(Base):
    __tablename__ = "login_attempts"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(150), nullable=False, index=True)
    ip_address = Column(String(45), nullable=False)
    attempted_at = Column(DateTime, default=datetime.utcnow, nullable=False)


# Database model: stores brute-force alerts and restrictions
class LoginAlert(Base):
    __tablename__ = "login_alerts"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(150), nullable=False, index=True)
    ip_address = Column(String(45), nullable=False)
    failed_attempts = Column(Integer, nullable=False)
    locked_until = Column(DateTime, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# Check whether login is temporarily blocked
def is_login_blocked(db: Session, email: str, ip_address: str):

    current_time = datetime.utcnow()

    alert = db.query(LoginAlert).filter(
        LoginAlert.email == email,
        LoginAlert.ip_address == ip_address,
        LoginAlert.is_active == True,
        LoginAlert.locked_until > current_time
    ).first()

    return alert is not None


# Record a failed login and detect brute-force activity
def record_failed_login(db: Session, email: str, ip_address: str):

    current_time = datetime.utcnow()
    time_limit = current_time - timedelta(
        minutes=TIME_WINDOW_MINUTES
    )

    attempt = LoginAttempt(
        email=email,
        ip_address=ip_address
    )

    db.add(attempt)
    db.commit()

    failed_count = db.query(LoginAttempt).filter(
        LoginAttempt.email == email,
        LoginAttempt.ip_address == ip_address,
        LoginAttempt.attempted_at >= time_limit
    ).count()

    if failed_count >= MAX_FAILED_ATTEMPTS:

        existing_alert = db.query(LoginAlert).filter(
            LoginAlert.email == email,
            LoginAlert.ip_address == ip_address,
            LoginAlert.is_active == True
        ).first()

        if existing_alert:
            if existing_alert.locked_until > current_time:
                return {
                    "message": "Account temporarily restricted",
                    "failed_attempts": failed_count
                }

            existing_alert.is_active = False

        alert = LoginAlert(
            email=email,
            ip_address=ip_address,
            failed_attempts=failed_count,
            locked_until=current_time + timedelta(
                minutes=LOCK_DURATION_MINUTES
            )
        )

        db.add(alert)
        db.commit()

        return {
            "message": "Brute-force activity detected",
            "failed_attempts": failed_count,
            "restriction_minutes": LOCK_DURATION_MINUTES
        }

    return {
        "message": "Failed login attempt recorded",
        "failed_attempts": failed_count,
        "remaining_attempts": MAX_FAILED_ATTEMPTS - failed_count
    }


# View recent failed login attempts
@router.get("/security/login-attempts")
def get_login_attempts(db: Session = Depends(get_db)):

    return db.query(LoginAttempt).order_by(
        LoginAttempt.id.desc()
    ).limit(100).all()


# View brute-force alerts
@router.get("/security/login-alerts")
def get_login_alerts(db: Session = Depends(get_db)):

    return db.query(LoginAlert).order_by(
        LoginAlert.id.desc()
    ).limit(100).all()
