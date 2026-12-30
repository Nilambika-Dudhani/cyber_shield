
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import Session

from database import Base, get_db

router = APIRouter(tags=["Incident Management"])


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    incident_type = Column(String(100), nullable=False)
    severity = Column(String(30), nullable=False)
    assigned_analyst = Column(String(150), nullable=True)
    status = Column(String(50), default="Open", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class IncidentNote(Base):
    __tablename__ = "incident_notes"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=False)
    note = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class IncidentHistory(Base):
    __tablename__ = "incident_history"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=False)
    action = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class IncidentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5)
    incident_type: str = Field(min_length=2, max_length=100)
    severity: str


class AnalystAssignment(BaseModel):
    analyst: str = Field(min_length=2, max_length=150)


class IncidentStatusUpdate(BaseModel):
    status: str


class IncidentNoteCreate(BaseModel):
    note: str = Field(min_length=2)


ALLOWED_SEVERITIES = ["Low", "Medium", "High", "Critical"]

ALLOWED_STATUSES = [
    "Open",
    "Under Investigation",
    "Resolved",
    "Closed"
]


@router.post("/incidents", status_code=201)
def create_incident(data: IncidentCreate, db: Session = Depends(get_db)):

    if data.severity not in ALLOWED_SEVERITIES:
        raise HTTPException(400, "Invalid severity")

    incident = Incident(
        title=data.title,
        description=data.description,
        incident_type=data.incident_type,
        severity=data.severity
    )

    db.add(incident)
    db.flush()

    db.add(IncidentHistory(
        incident_id=incident.id,
        action="Incident Created"
    ))

    db.commit()
    db.refresh(incident)

    return {
        "message": "Incident created successfully",
        "data": {
            "id": incident.id,
            "title": incident.title,
            "status": incident.status
        }
    }


@router.get("/incidents")
def view_incidents(db: Session = Depends(get_db)):

    return db.query(Incident).order_by(
        Incident.id.desc()
    ).all()


@router.get("/incidents/{incident_id}")
def view_incident(incident_id: int, db: Session = Depends(get_db)):

    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(404, "Incident not found")

    return incident


@router.put("/incidents/{incident_id}/assign")
def assign_analyst(
    incident_id: int,
    data: AnalystAssignment,
    db: Session = Depends(get_db)
):

    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(404, "Incident not found")

    incident.assigned_analyst = data.analyst

    db.add(IncidentHistory(
        incident_id=incident_id,
        action=f"Analyst assigned: {data.analyst}"
    ))

    db.commit()

    return {"message": "Analyst assigned successfully"}


@router.put("/incidents/{incident_id}/status")
def update_status(
    incident_id: int,
    data: IncidentStatusUpdate,
    db: Session = Depends(get_db)
):

    if data.status not in ALLOWED_STATUSES:
        raise HTTPException(400, "Invalid incident status")

    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(404, "Incident not found")

    incident.status = data.status

    db.add(IncidentHistory(
        incident_id=incident_id,
        action=f"Status updated to {data.status}"
    ))

    db.commit()

    return {"message": "Incident status updated successfully"}


@router.post("/incidents/{incident_id}/notes", status_code=201)
def add_note(
    incident_id: int,
    data: IncidentNoteCreate,
    db: Session = Depends(get_db)
):

    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(404, "Incident not found")

    note = IncidentNote(
        incident_id=incident_id,
        note=data.note
    )

    db.add(note)

    db.add(IncidentHistory(
        incident_id=incident_id,
        action="Investigation note added"
    ))

    db.commit()
    db.refresh(note)

    return {
        "message": "Investigation note added",
        "note_id": note.id
    }


@router.get("/incidents/{incident_id}/notes")
def view_notes(incident_id: int, db: Session = Depends(get_db)):

    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(404, "Incident not found")

    return db.query(IncidentNote).filter(
        IncidentNote.incident_id == incident_id
    ).all()


@router.get("/incidents/{incident_id}/history")
def view_history(incident_id: int, db: Session = Depends(get_db)):

    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(404, "Incident not found")

    return db.query(IncidentHistory).filter(
        IncidentHistory.incident_id == incident_id
    ).order_by(IncidentHistory.id.asc()).all()
