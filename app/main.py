
from fastapi import FastAPI

app = FastAPI(
    title="Airrigate API",
    description="Backend API for agricultural irrigation telemetry",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to Airrigate API",
        "status": "running"
    }
