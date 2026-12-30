
from fastapi import FastAPI

from database import Base, engine

# Existing modules
from modules.url_detection import router as url_router
from modules.login_monitoring import router as login_router
from modules.authentication import router as auth_router
from modules.fraud_reports import router as fraud_router

# Additional modules
from modules.ip_monitoring import router as ip_router
from modules.transaction_fraud import router as transaction_router

# New modules
from modules.incident_management import router as incident_router
from modules.file_screening import router as file_router
from modules.security_logs import router as logs_router
from modules.account_monitoring import router as account_router


app = FastAPI(
    title="CyberShield",
    description="Cybercrime Reporting, Fraud Detection and Intrusion Monitoring System",
    version="1.0.0"
)


# Register all 10 module routers
app.include_router(auth_router)
app.include_router(url_router)
app.include_router(login_router)
app.include_router(fraud_router)
app.include_router(ip_router)
app.include_router(transaction_router)
app.include_router(incident_router)
app.include_router(file_router)
app.include_router(logs_router)
app.include_router(account_router)


# Create all registered database tables
Base.metadata.create_all(bind=engine)


@app.get("/")
def home():
    return {
        "message": "Welcome to CyberShield API",
        "status": "Running",
        "modules": [
            "User Authentication",
            "Fraud Report Management",
            "Suspicious URL Detection",
            "Failed Login Monitoring",
            "Suspicious IP Monitoring",
            "Transaction Fraud Detection",
            "Incident Management",
            "File Screening",
            "Security Log Monitoring",
            "Account Activity and Session Monitoring"
        ]
    }
