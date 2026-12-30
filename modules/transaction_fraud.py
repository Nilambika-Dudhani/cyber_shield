
from datetime import datetime, timedelta
from decimal import Decimal
import ipaddress

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, validator
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Numeric,
    func
)
from sqlalchemy.orm import Session

from database import Base, get_db


router = APIRouter(
    prefix="/transaction-fraud",
    tags=["Transaction Fraud"]
)


# ---------------- DATABASE MODEL ----------------

class TransactionRecord(Base):

    __tablename__ = "transaction_records"

    id = Column(Integer, primary_key=True, index=True)

    account_id = Column(String(100), nullable=False, index=True)

    transaction_amount = Column(
        Numeric(12, 2),
        nullable=False
    )

    transaction_type = Column(String(20), nullable=False)

    merchant_name = Column(String(150), nullable=False)

    ip_address = Column(String(45), nullable=False)

    risk_score = Column(Integer, default=0)

    risk_level = Column(String(30), default="Low Risk")

    reason = Column(String(500))

    created_at = Column(DateTime, default=datetime.utcnow)


# ---------------- PYDANTIC SCHEMA ----------------

class TransactionCreate(BaseModel):

    account_id: str = Field(..., min_length=1, max_length=100)

    transaction_amount: Decimal = Field(
        ...,
        gt=0,
        max_digits=12,
        decimal_places=2
    )

    transaction_type: str

    merchant_name: str = Field(
        ...,
        min_length=1,
        max_length=150
    )

    ip_address: str

    @validator("transaction_type")
    def validate_transaction_type(cls, value):

        value = value.lower()

        if value not in ["credit", "debit"]:
            raise ValueError(
                "Transaction type must be credit or debit"
            )

        return value

    @validator("ip_address")
    def validate_ip(cls, value):

        try:
            return str(ipaddress.ip_address(value))
        except ValueError:
            raise ValueError("Invalid IP address")


# ---------------- FRAUD DETECTION LOGIC ----------------

def calculate_fraud_risk(
    amount,
    recent_count,
    is_new_ip
):

    score = 0
    reasons = []

    # Rule 1: High transaction amount

    if amount > Decimal("50000"):

        score += 30

        reasons.append(
            "High transaction amount"
        )

    # Rule 2: Multiple transactions

    if recent_count >= 5:

        score += 30

        reasons.append(
            "More than 5 transactions in 10 minutes"
        )

    # Rule 3: New IP address

    if is_new_ip:

        score += 20

        reasons.append(
            "Transaction from a new IP address"
        )

    # Risk classification

    if score >= 60:

        risk_level = "High Risk"

    elif score >= 30:

        risk_level = "Medium Risk"

    else:

        risk_level = "Low Risk"

    return score, risk_level, reasons


# ---------------- ANALYSE TRANSACTION ----------------

@router.post("/analyze")
def analyze_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db)
):

    try:

        current_time = datetime.utcnow()

        time_limit = current_time - timedelta(minutes=10)

        # Count previous transactions for this account

        recent_count = db.query(
            func.count(TransactionRecord.id)
        ).filter(
            TransactionRecord.account_id == data.account_id,
            TransactionRecord.created_at >= time_limit
        ).scalar() or 0

        # Check whether this account has used this IP before

        previous_ip = db.query(
            TransactionRecord.id
        ).filter(
            TransactionRecord.account_id == data.account_id,
            TransactionRecord.ip_address == data.ip_address
        ).first()

        is_new_ip = previous_ip is None

        # Calculate fraud risk

        score, risk_level, reasons = calculate_fraud_risk(
            data.transaction_amount,
            recent_count,
            is_new_ip
        )

        reason_text = (
            ", ".join(reasons)
            if reasons
            else "No suspicious transaction pattern detected"
        )

        # Save transaction in database

        transaction = TransactionRecord(

            account_id=data.account_id,

            transaction_amount=data.transaction_amount,

            transaction_type=data.transaction_type,

            merchant_name=data.merchant_name,

            ip_address=data.ip_address,

            risk_score=score,

            risk_level=risk_level,

            reason=reason_text

        )

        db.add(transaction)

        db.commit()

        db.refresh(transaction)

        return {

            "message": "Transaction analysed successfully",

            "transaction_id": transaction.id,

            "account_id": transaction.account_id,

            "transaction_amount": str(
                transaction.transaction_amount
            ),

            "transaction_type": transaction.transaction_type,

            "merchant_name": transaction.merchant_name,

            "ip_address": transaction.ip_address,

            "risk_score": score,

            "risk_level": risk_level,

            "reasons": reasons,

            "created_at": transaction.created_at

        }

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to analyse transaction"
        )


# ---------------- GET ALL TRANSACTIONS ----------------

@router.get("/")
def get_all_transactions(
    db: Session = Depends(get_db)
):

    transactions = db.query(
        TransactionRecord
    ).order_by(
        TransactionRecord.created_at.desc()
    ).all()

    return transactions


# ---------------- GET SUSPICIOUS TRANSACTIONS ----------------

@router.get("/suspicious")
def get_suspicious_transactions(
    db: Session = Depends(get_db)
):

    transactions = db.query(
        TransactionRecord
    ).filter(
        TransactionRecord.risk_level.in_(
            ["Medium Risk", "High Risk"]
        )
    ).order_by(
        TransactionRecord.created_at.desc()
    ).all()

    return transactions


# ---------------- GET TRANSACTION STATISTICS ----------------

@router.get("/stats")
def get_transaction_statistics(
    db: Session = Depends(get_db)
):

    total = db.query(
        func.count(TransactionRecord.id)
    ).scalar() or 0

    low = db.query(
        func.count(TransactionRecord.id)
    ).filter(
        TransactionRecord.risk_level == "Low Risk"
    ).scalar() or 0

    medium = db.query(
        func.count(TransactionRecord.id)
    ).filter(
        TransactionRecord.risk_level == "Medium Risk"
    ).scalar() or 0

    high = db.query(
        func.count(TransactionRecord.id)
    ).filter(
        TransactionRecord.risk_level == "High Risk"
    ).scalar() or 0

    return {

        "total_transactions": total,

        "low_risk": low,

        "medium_risk": medium,

        "high_risk": high

    }


# ---------------- GET TRANSACTION BY ID ----------------

@router.get("/{transaction_id}")
def get_transaction(
    transaction_id: int,
    db: Session = Depends(get_db)
):

    transaction = db.query(
        TransactionRecord
    ).filter(
        TransactionRecord.id == transaction_id
    ).first()

    if not transaction:

        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    return transaction
