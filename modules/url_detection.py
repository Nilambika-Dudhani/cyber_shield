
from urllib.parse import urlparse
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, HttpUrl
from sqlalchemy import Column, Integer, String, DateTime, JSON
from sqlalchemy.orm import Session

from database import Base, get_db


router = APIRouter(tags=["URL Detection"])


SHORTENERS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "shorturl.at"
}

SUSPICIOUS_KEYWORDS = {
    "login",
    "verify",
    "password",
    "banking",
    "account-update",
    "free-prize"
}

BLOCKLIST = set()


# 1. Database model

class URLAnalysis(Base):
    __tablename__ = "url_analyses"

    id = Column(Integer, primary_key=True, index=True)
    submitted_url = Column(String(2048), nullable=False)
    risk_score = Column(Integer, nullable=False)
    risk_level = Column(String(20), nullable=False)
    findings = Column(JSON, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )


# 2. Request schema

class URLRequest(BaseModel):
    url: HttpUrl


# 3. URL validation

def is_valid_url(url: str):
    try:
        parsed = urlparse(url)

        return (
            parsed.scheme.lower() in ("http", "https")
            and parsed.hostname is not None
        )
    except ValueError:
        return False


# 4. Risk score calculation

def calculate_risk_score(url: str):
    score = 0
    findings = []

    parsed = urlparse(url)
    domain = parsed.hostname.lower()

    if parsed.scheme.lower() == "http":
        score += 20
        findings.append("URL does not use HTTPS")

    if domain in SHORTENERS:
        score += 20
        findings.append("URL uses a known URL shortener")

    if domain in BLOCKLIST:
        score += 60
        findings.append("Domain is present in the blocklist")

    url_text = url.lower()

    if any(keyword in url_text for keyword in SUSPICIOUS_KEYWORDS):
        score += 20
        findings.append("URL contains suspicious keywords")

    score = min(score, 100)

    return score, findings


# 5. Risk classification

def classify_risk(score: int):

    if score < 30:
        return "Low"

    elif score < 70:
        return "Medium"

    else:
        return "High"


# 6. Analyze URL API

@router.post("/url/analyze")
def analyze_url(request: URLRequest, db: Session = Depends(get_db)):

    url = str(request.url)

    if not is_valid_url(url):
        raise HTTPException(
            status_code=400,
            detail="Invalid URL"
        )

    score, findings = calculate_risk_score(url)
    risk_level = classify_risk(score)

    analysis = URLAnalysis(
        submitted_url=url,
        risk_score=score,
        risk_level=risk_level,
        findings=findings
    )

    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    return {
        "message": "URL analysis completed",
        "id": analysis.id,
        "url": analysis.submitted_url,
        "risk_score": analysis.risk_score,
        "risk_level": analysis.risk_level,
        "findings": analysis.findings
    }


# 7. Get URL analysis history

@router.get("/url/history")
def get_url_history(db: Session = Depends(get_db)):

    return db.query(URLAnalysis).order_by(
        URLAnalysis.id.desc()
    ).all()


# 8. Get individual URL analysis

@router.get("/url/{analysis_id}")
def get_url_analysis(analysis_id: int, db: Session = Depends(get_db)):

    analysis = db.query(URLAnalysis).filter(
        URLAnalysis.id == analysis_id
    ).first()

    if not analysis:
        raise HTTPException(
            status_code=404,
            detail="URL analysis not found"
        )

    return analysis
