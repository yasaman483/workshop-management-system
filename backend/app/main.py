from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.db.session import engine, SessionLocal
from app.modules.auth.router import router as auth_router
from app.modules.bookings.router import router as bookings_router
from app.modules.vehicles.router import router as vehicles_router
from app.modules.workshops.router import router as workshop_router
from app.modules.admin.router import router as admin_router
from app.modules.reviews.router import router as reviews_router
from app.modules.notifications.router import router as notifications_router
from contextlib import asynccontextmanager
from app.modules.auth.fixed_admin import ensure_fixed_admin
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.modules.notifications.sms_worker import process_sms_queue
from app.modules.notifications.reminders import enqueue_appointment_reminders
@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_fixed_admin(SessionLocal)

    scheduler = None
    if settings.SMS_ENABLED:
        scheduler = AsyncIOScheduler(timezone="UTC")
        scheduler.add_job(
            process_sms_queue,
            trigger="interval",
            seconds=settings.SMS_POLL_SECONDS,
            id="process_sms_queue",
            max_instances=1,
            coalesce=True,
        )
        scheduler.add_job(
            enqueue_appointment_reminders,
            trigger="interval",
            seconds=settings.REMINDER_POLL_SECONDS,
            id="enqueue_appointment_reminders",
            max_instances=1,
            coalesce=True,
        )
        scheduler.start()

    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.shutdown(wait=False)

app = FastAPI(
    title="Workshop Management API",
    description="API for Workshop Management System",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(bookings_router)
app.include_router(vehicles_router)
app.include_router(workshop_router)
from app.modules.workshops.operations import router as operations_router
app.include_router(operations_router)
app.include_router(admin_router)
app.include_router(reviews_router)
app.include_router(notifications_router)


@app.get("/", tags=["System"])
def root():
    return {
        "message": "Workshop Management API is running"
    }


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy"
    }


@app.get("/health/db", tags=["System"])
def database_health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except Exception as error:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "detail": str(error)
        }
