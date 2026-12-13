from fastapi import FastAPI

from app.routes.telemetry import router as telemetry_router
from app.routes.devices import router as devices_router
from app.routes.reports import router as reports_router


app = FastAPI(
    title="Airrigate API",
    description="Backend API for agricultural irrigation telemetry",
    version="1.0.0"
)


app.include_router(telemetry_router)
app.include_router(devices_router)
app.include_router(reports_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Airrigate API",
        "status": "running"
    }