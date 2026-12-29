
from fastapi import FastAPI

from database import Base, engine

from modules.url_detection import router as url_router
from modules.login_monitoring import router as login_router
from modules.authentication import router as auth_router
from modules.fraud_reports import router as fraud_router


app = FastAPI(
    title="CyberShield",
    description="Cybercrime Reporting, Fraud Detection and Intrusion Monitoring System",
    version="1.0.0"
)


app.include_router(url_router)
app.include_router(login_router)
app.include_router(auth_router)
app.include_router(fraud_router)


# Create all registered database tables
Base.metadata.create_all(bind=engine)


@app.get("/")
def home():
    return {
        "message": "Welcome to CyberShield API",
        "status": "Running"
    }
