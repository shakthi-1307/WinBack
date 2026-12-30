"""The web app. Wiring only — no business logic lives here.

    uvicorn backend.api.app:app --reload
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.api.routes import (
    health_routes,
    payment_routes,
    recovery_routes,
    results_routes,
    safety_routes,
)
from backend.live_recovery.recovery_session import RecoveryError, UnknownPaymentError

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"

app = FastAPI(title="WinBack", version="2.0")

for routes in (health_routes, recovery_routes, payment_routes, safety_routes, results_routes):
    app.include_router(routes.router)


@app.exception_handler(RecoveryError)
def cannot_do_that_now(request: Request, error: RecoveryError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(UnknownPaymentError)
def not_found(request: Request, error: UnknownPaymentError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": "That payment doesn't exist."})


for folder in ("styles", "scripts", "fonts"):
    app.mount(f"/{folder}", StaticFiles(directory=FRONTEND_DIR / folder), name=folder)


@app.get("/", include_in_schema=False)
def dashboard_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")
