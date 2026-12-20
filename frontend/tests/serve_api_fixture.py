"""Serve the unmodified GitHub API with an isolated, disposable SQLite database.

Only used for frontend integration tests; never points to a user's database.
Run with the dependencies from the source backend's requirements.txt.
"""
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
backend = ROOT.parent / 'backend'
if not (backend / 'app/main.py').is_file():
    backend = ROOT / '.local/workshop-management-system/backend'
port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
if not (backend / 'app/main.py').is_file():
    raise SystemExit('Clone the users-management-api branch into .local/workshop-management-system first.')
sys.path.insert(0, str(backend))

local = ROOT / '.local'
local.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='api-fixture-', dir=local) as folder:
    os.environ['DATABASE_URL'] = 'sqlite:///' + (Path(folder) / 'fixture.sqlite').as_posix()
    os.environ['SECRET_KEY'] = 'frontend-integration-tests-only-never-production-0123456789'

    from app.db.base import Base
    from app.db.session import SessionLocal, engine
    from app.modules.auth.models import User, UserRole
    from app.core.security import hash_password
    from app.main import app
    import uvicorn

    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for phone, role, active in [('09000000000', UserRole.ADMIN, True), ('09000000001', UserRole.CUSTOMER, False)]:
            db.add(User(first_name='Integration', last_name='Fixture', phone=phone,
                        password_hash=hash_password('Passw0rd1'), role=role, is_active=active))
        db.commit()
    print(f'Serving original users-management-api routes with disposable SQLite test data on port {port}.', flush=True)
    try:
        uvicorn.run(app, host='0.0.0.0', port=port, log_level='warning')
    finally:
        engine.dispose()
