"""Start the real FastAPI app with synthetic accounts only in a runner-created database."""

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal, engine
from app.main import app
from app.modules.auth.models import User, UserRole
import uvicorn

name = os.environ.get("WORKSHOP_CHECK_DATABASE", "")
if (
    not re.fullmatch(r"workshop_check_[0-9a-f]{32}", name)
    or engine.url.database != name
    or settings.SMS_ENABLED
):
    raise SystemExit("Require the isolated browser test runner")

with SessionLocal() as db:
    for i, role in enumerate([UserRole.ADMIN, UserRole.CUSTOMER]):
        db.add(
            User(
                first_name="کاربر",
                last_name="آزمایشی",
                phone=f"0900000000{i}",
                role=role,
                password_hash=hash_password("Passw0rd1"),
                is_active=i == 0,
            )
        )
    db.commit()


@app.middleware("http")
async def mark_fixture(request, call_next):
    response = await call_next(request)
    response.headers["X-Frontend-Fixture"] = "vehicles-disposable"
    return response


uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
