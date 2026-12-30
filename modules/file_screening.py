
import hashlib
import uuid
from pathlib import Path
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import Session

from database import Base, get_db

router = APIRouter(tags=["File Screening"])

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

MAX_FILE_SIZE = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = (".pdf", ".txt", ".jpg", ".png")


class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    file_hash = Column(String(64), index=True, nullable=False)
    file_size = Column(Integer, nullable=False)
    upload_time = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class KnownMaliciousHash(Base):
    __tablename__ = "known_malicious_hashes"

    id = Column(Integer, primary_key=True, index=True)
    file_hash = Column(String(64), unique=True, nullable=False)
    description = Column(String(255), nullable=True)


class FileScanHistory(Base):
    __tablename__ = "file_scan_history"

    id = Column(Integer, primary_key=True, index=True)
    file_id = Column(Integer, ForeignKey("uploaded_files.id"), nullable=False)
    result = Column(String(100), nullable=False)
    severity = Column(String(30), nullable=False)
    scan_time = Column(DateTime, default=lambda: datetime.now(timezone.utc))


@router.post("/files/upload", status_code=201)
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    if not file.filename:
        raise HTTPException(400, "Filename is required")

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "Invalid file type")

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(400, "Empty file")

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "File size exceeds 5 MB")

    file_hash = hashlib.sha256(content).hexdigest()

    stored_filename = f"{uuid.uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / stored_filename

    try:
        file_path.write_bytes(content)

        record = UploadedFile(
            filename=Path(file.filename).name,
            stored_filename=stored_filename,
            file_hash=file_hash,
            file_size=len(content)
        )

        db.add(record)
        db.commit()
        db.refresh(record)

    except Exception:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(500, "File upload could not be saved")

    return {
        "message": "File uploaded successfully",
        "file_id": record.id,
        "filename": record.filename,
        "sha256": record.file_hash,
        "size": record.file_size
    }


@router.post("/files/{file_id}/scan")
def scan_file(file_id: int, db: Session = Depends(get_db)):

    uploaded_file = db.query(UploadedFile).filter(
        UploadedFile.id == file_id
    ).first()

    if not uploaded_file:
        raise HTTPException(404, "File not found")

    malicious_hash = db.query(KnownMaliciousHash).filter(
        KnownMaliciousHash.file_hash == uploaded_file.file_hash
    ).first()

    if malicious_hash:
        result = "Known Malicious Hash Detected"
        severity = "High"
    else:
        result = "No Known Threat Found"
        severity = "Low"

    scan = FileScanHistory(
        file_id=file_id,
        result=result,
        severity=severity
    )

    db.add(scan)
    db.commit()
    db.refresh(scan)

    return {
        "file_id": file_id,
        "filename": uploaded_file.filename,
        "sha256": uploaded_file.file_hash,
        "scan_result": result,
        "severity": severity,
        "scan_id": scan.id
    }


@router.get("/files")
def view_uploaded_files(db: Session = Depends(get_db)):

    return db.query(UploadedFile).order_by(
        UploadedFile.id.desc()
    ).all()


@router.get("/files/scan-history")
def get_scan_history(db: Session = Depends(get_db)):

    return db.query(FileScanHistory).order_by(
        FileScanHistory.id.desc()
    ).all()
