
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, Text, DateTime, func
from sqlalchemy.orm import Session

from database import Base, get_db

router = APIRouter(tags=["Security Log Monitoring"])


class SecurityLog(Base):
    __tablename__ = "security_logs"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    username = Column(String(150), nullable=True)
    source_ip = Column(String(45), nullable=True)
    severity = Column(String(30), nullable=False)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


class SecurityLogCreate(BaseModel):
    event_type: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=3)
    username: str | None = None
    source_ip: str | None = None
    severity: str = "Low"


ALLOWED_SEVERITIES = ["Low", "Medium", "High", "Critical"]


@router.post("/logs", status_code=201)
def create_security_log(
    data: SecurityLogCreate,
    db: Session = Depends(get_db)
):

    if data.severity not in ALLOWED_SEVERITIES:
        raise HTTPException(400, "Invalid severity")

    log = SecurityLog(
        event_type=data.event_type,
        description=data.description,
        username=data.username,
        source_ip=data.source_ip,
        severity=data.severity
    )

    db.add(log)
    db.commit()
    db.refresh(log)

    suspicious_activity = False
    repeated_count = 0

    if data.source_ip:

        time_limit = datetime.now(timezone.utc) - timedelta(minutes=10)

        repeated_count = db.query(SecurityLog).filter(
            SecurityLog.source_ip == data.source_ip,
            SecurityLog.event_type == data.event_type,
            SecurityLog.created_at >= time_limit
        ).count()

        if repeated_count >= 5:
            suspicious_activity = True

    return {
        "message": "Security log recorded",
        "log_id": log.id,
        "severity": log.severity,
        "suspicious_activity": suspicious_activity,
        "matching_events_in_10_minutes": repeated_count
    }


@router.get("/logs")
def view_security_logs(
    severity: str | None = None,
    event_type: str | None = None,
    source_ip: str | None = None,
    db: Session = Depends(get_db)
):

    query = db.query(SecurityLog)

    if severity:
        if severity not in ALLOWED_SEVERITIES:
            raise HTTPException(400, "Invalid severity")

        query = query.filter(SecurityLog.severity == severity)

    if event_type:
        query = query.filter(SecurityLog.event_type == event_type)

    if source_ip:
        query = query.filter(SecurityLog.source_ip == source_ip)

    return query.order_by(SecurityLog.id.desc()).all()


@router.get("/logs/summary")
def security_log_summary(db: Session = Depends(get_db)):

    total_logs = db.query(SecurityLog).count()

    severity_summary = db.query(
        SecurityLog.severity,
        func.count(SecurityLog.id)
    ).group_by(SecurityLog.severity).all()

    return {
        "total_logs": total_logs,
        "severity_summary": {
            severity: count
            for severity, count in severity_summary
        }
    }

@router.get("/logs/{log_id}")
def view_security_log(
    log_id: int,
    db: Session = Depends(get_db)
):

    log = db.query(SecurityLog).filter(
        SecurityLog.id == log_id
    ).first()

    if not log:
        raise HTTPException(404, "Security log not found")

    return log


