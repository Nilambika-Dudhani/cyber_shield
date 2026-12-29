
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import Session

from database import Base, get_db
from modules.authentication import get_current_user, AuthUser


router = APIRouter(
    prefix="/fraud-reports",
    tags=["Fraud Reports"]
)


# Database model
class FraudReport(Base):
    __tablename__ = "cs_fraud_reports"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("cs_auth_users.id"),
        nullable=False
    )

    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    fraud_type = Column(String(100), nullable=False)
    amount = Column(String(50), nullable=True)
    status = Column(String(50), default="Pending")
    created_at = Column(DateTime, default=datetime.utcnow)


# Request schema
class FraudReportRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10)
    fraud_type: str = Field(min_length=2, max_length=100)
    amount: str | None = None


# Submit a fraud complaint
@router.post("/submit")
def submit_report(
    data: FraudReportRequest,
    db: Session = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user)
):

    report = FraudReport(
        user_id=current_user.id,
        title=data.title,
        description=data.description,
        fraud_type=data.fraud_type,
        amount=data.amount
    )

    db.add(report)
    db.commit()
    db.refresh(report)

    return {
        "message": "Fraud report submitted successfully",
        "report_id": report.id,
        "status": report.status
    }


# View reports submitted by the logged-in user
@router.get("/my-reports")
def get_my_reports(
    db: Session = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user)
):

    reports = db.query(FraudReport).filter(
        FraudReport.user_id == current_user.id
    ).order_by(FraudReport.id.desc()).all()

    return reports


# View one report belonging to the logged-in user
@router.get("/{report_id}")
def get_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user)
):

    report = db.query(FraudReport).filter(
        FraudReport.id == report_id,
        FraudReport.user_id == current_user.id
    ).first()

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Fraud report not found"
        )

    return report
