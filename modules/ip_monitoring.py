
from datetime import datetime, timedelta
import ipaddress

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, validator
from sqlalchemy import Column, Integer, String, DateTime, func
from sqlalchemy.orm import Session

from database import Base, get_db


router = APIRouter(
    prefix="/ip-monitoring",
    tags=["IP Monitoring"]
)


# ---------------- DATABASE MODEL ----------------

class IPMonitoring(Base):
    __tablename__ = "ip_monitoring"

    id = Column(Integer, primary_key=True, index=True)
    ip_address = Column(String(45), nullable=False, index=True)
    event_type = Column(String(20), nullable=False)
    failed_attempts = Column(Integer, default=0)
    successful_attempts = Column(Integer, default=0)
    risk_score = Column(Integer, default=0)
    status = Column(String(30), default="Normal")
    reason = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)


# ---------------- PYDANTIC SCHEMA ----------------

class IPActivityCreate(BaseModel):

    ip_address: str
    event_type: str = Field(
        ...,
        description="Use failed_login or successful_login"
    )

    @validator("ip_address")
    def validate_ip(cls, value):
        try:
            return str(ipaddress.ip_address(value))
        except ValueError:
            raise ValueError("Invalid IP address")

    @validator("event_type")
    def validate_event(cls, value):
        value = value.lower()

        if value not in ["failed_login", "successful_login"]:
            raise ValueError(
                "Event must be failed_login or successful_login"
            )

        return value


# ---------------- RISK DETECTION ----------------

def calculate_ip_risk(failed_attempts):

    if failed_attempts >= 10:
        return 80, "High Risk", "10 or more failed login attempts"

    elif failed_attempts >= 6:
        return 50, "Suspicious", "Repeated failed login attempts"

    elif failed_attempts >= 4:
        return 20, "Suspicious", "Multiple failed login attempts"

    else:
        return 0, "Normal", "No significant suspicious activity"


# ---------------- RECORD IP ACTIVITY ----------------

@router.post("/record")
def record_ip_activity(
    data: IPActivityCreate,
    db: Session = Depends(get_db)
):

    try:
        current_time = datetime.utcnow()
        time_limit = current_time - timedelta(minutes=15)

        # Count failed attempts from this IP in last 15 minutes

        failed_count = db.query(func.count(IPMonitoring.id)).filter(
            IPMonitoring.ip_address == data.ip_address,
            IPMonitoring.event_type == "failed_login",
            IPMonitoring.created_at >= time_limit
        ).scalar() or 0

        if data.event_type == "failed_login":
            failed_count += 1

        successful_count = db.query(func.count(IPMonitoring.id)).filter(
            IPMonitoring.ip_address == data.ip_address,
            IPMonitoring.event_type == "successful_login",
            IPMonitoring.created_at >= time_limit
        ).scalar() or 0

        if data.event_type == "successful_login":
            successful_count += 1

        score, status, reason = calculate_ip_risk(failed_count)

        record = IPMonitoring(
            ip_address=data.ip_address,
            event_type=data.event_type,
            failed_attempts=failed_count,
            successful_attempts=successful_count,
            risk_score=score,
            status=status,
            reason=reason
        )

        db.add(record)
        db.commit()
        db.refresh(record)

        return {
            "message": "IP activity recorded successfully",
            "id": record.id,
            "ip_address": record.ip_address,
            "event_type": record.event_type,
            "failed_attempts": failed_count,
            "successful_attempts": successful_count,
            "risk_score": score,
            "status": status,
            "reason": reason
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to record IP activity"
        )


# ---------------- GET ALL IP RECORDS ----------------

@router.get("/")
def get_all_ip_records(db: Session = Depends(get_db)):

    records = db.query(IPMonitoring).order_by(
        IPMonitoring.created_at.desc()
    ).all()

    return records


# ---------------- GET SUSPICIOUS IP RECORDS ----------------

@router.get("/suspicious")
def get_suspicious_ips(db: Session = Depends(get_db)):

    records = db.query(IPMonitoring).filter(
        IPMonitoring.status.in_(["Suspicious", "High Risk"])
    ).order_by(
        IPMonitoring.created_at.desc()
    ).all()

    return records


# ---------------- GET IP STATISTICS ----------------

@router.get("/stats")
def get_ip_statistics(db: Session = Depends(get_db)):

    total = db.query(func.count(IPMonitoring.id)).scalar() or 0

    normal = db.query(func.count(IPMonitoring.id)).filter(
        IPMonitoring.status == "Normal"
    ).scalar() or 0

    suspicious = db.query(func.count(IPMonitoring.id)).filter(
        IPMonitoring.status == "Suspicious"
    ).scalar() or 0

    high_risk = db.query(func.count(IPMonitoring.id)).filter(
        IPMonitoring.status == "High Risk"
    ).scalar() or 0

    return {
        "total_records": total,
        "normal_records": normal,
        "suspicious_records": suspicious,
        "high_risk_records": high_risk
    }


# ---------------- GET RECORD BY ID ----------------

@router.get("/{record_id}")
def get_ip_record(
    record_id: int,
    db: Session = Depends(get_db)
):

    record = db.query(IPMonitoring).filter(
        IPMonitoring.id == record_id
    ).first()

    if not record:
        raise HTTPException(
            status_code=404,
            detail="IP monitoring record not found"
        )

    return record
