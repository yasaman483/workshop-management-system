from fastapi import FastAPI
from sqlalchemy import text
from app.db.session import engine

app = FastAPI(
    title="Workshop Management API",
    description="API for Workshop Management System",
    version="1.0.0",
)


@app.get("/")
def root():
    return {
        "message": "Workshop Management API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.get("/health/db")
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
