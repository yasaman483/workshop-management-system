"""Run the original vehicles backend with disposable data, never the user's DB.

Usage: python tests/serve_vehicle_fixture.py /path/to/source/backend [port]
The backend must be checked out from vehicles-development (see docs/vehicles.md).
"""
import os
from pathlib import Path
import runpy
import sys
import tempfile

backend = Path(sys.argv[1]).resolve()
port = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
if not (backend / 'app/modules/vehicles/router.py').is_file():
    raise SystemExit('Use the vehicles-development backend checkout.')
sys.path.insert(0, str(backend))

with tempfile.TemporaryDirectory(prefix='makamen-vehicles-') as folder:
    os.environ['DATABASE_URL'] = 'sqlite:///' + (Path(folder) / 'fixture.sqlite').as_posix()
    os.environ['SECRET_KEY'] = 'isolated-vehicle-tests-only-not-production-0123456789'
    from app.db.base import Base
    from app.db.session import SessionLocal, engine
    from app.modules.auth.models import User, UserRole
    from app.modules.vehicles.models import VehicleBrand, VehicleModel, VehicleType
    from app.core.security import hash_password
    from app.main import app
    import uvicorn

    @app.middleware('http')
    async def mark_disposable_fixture(request, call_next):
        response = await call_next(request)
        response.headers['X-Frontend-Fixture'] = 'vehicles-disposable'
        return response

    catalog = runpy.run_path(str(backend / 'alembic/versions/0002_seed_vehicle_catalog.py'))['CATALOG']
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for name, models in catalog.items():
            brand = VehicleBrand(name=name)
            db.add(brand)
            db.flush()
            for model, kind in models:
                db.add(VehicleModel(brand_id=brand.id, name=model, vehicle_type=VehicleType(kind)))
        for phone, role, active in [('09000000000', UserRole.ADMIN, True), ('09000000001', UserRole.CUSTOMER, False)]:
            db.add(User(first_name='Integration', last_name='Fixture', phone=phone,
                        password_hash=hash_password('Passw0rd1'), role=role, is_active=active))
        db.commit()
    print(f'Original vehicles-development API and catalog, disposable SQLite, port {port}.', flush=True)
    try:
        uvicorn.run(app, host='0.0.0.0', port=port, log_level='warning')
    finally:
        engine.dispose()
