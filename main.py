
from fastapi import FastAPI

from database import Base, engine

# Existing modules
from modules.url_detection import router as url_router
from modules.login_monitoring import router as login_router
from modules.authentication import router as auth_router
from modules.fraud_reports import router as fraud_router

# Your modules
from modules.ip_monitoring import router as ip_router
from modules.transaction_fraud import router as transaction_router


app = FastAPI(
    title="CyberShield",
    description="Cybercrime Reporting, Fraud Detection and Intrusion Monitoring System",
    version="1.0.0"
)


# Register existing routers
app.include_router(url_router)
app.include_router(login_router)
app.include_router(auth_router)
app.include_router(fraud_router)

# Register your routers
app.include_router(ip_router)
app.include_router(transaction_router)


# Create all registered database tables
Base.metadata.create_all(bind=engine)


@app.get("/")
def home():
    return {
        "message": "Welcome to CyberShield API",
        "status": "Running"
    }
