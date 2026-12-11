from fastapi import FastAPI

from app.routes.telemetry import router as telemetry_router


app = FastAPI(
    title="Airrigate API",
    description="Backend API for agricultural irrigation telemetry",
    version="1.0.0"
)


app.include_router(telemetry_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Airrigate API",
        "status": "running"
    }