from fastapi import FastAPI

app = FastAPI(
    title="CyberShield",
    description="Cybercrime Reporting, Fraud Detection and Intrusion Monitoring System",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to CyberShield API",
        "status": "Running"
    }