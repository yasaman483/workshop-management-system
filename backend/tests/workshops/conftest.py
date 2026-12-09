import pytest
from fastapi.testclient import TestClient
from sqlalchemy import CheckConstraint, create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def db_session():
    from app.db.base import Base
    import app.modules.auth.models  # noqa: F401
    import app.modules.workshops.models  # noqa: F401

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    removed: list[tuple[object, CheckConstraint]] = []
    for table in Base.metadata.tables.values():
        pg_checks = [
            c for c in list(table.constraints)
            if isinstance(c, CheckConstraint) and "INTERVAL" in str(c.sqltext).upper()
        ]
        for c in pg_checks:
            table.constraints.remove(c)
            removed.append((table, c))

    try:
        Base.metadata.create_all(engine)
    finally:
        for table, c in removed:
            table.constraints.add(c)

    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def client(db_session, tmp_path, monkeypatch):
    from app.core.config import settings
    from app.db.session import get_db
    from app.main import app

    monkeypatch.setattr(settings, "MEDIA_ROOT", str(tmp_path / "media"))

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def create_province(db_session):
    """Create and persist a Province test record."""
    from app.modules.workshops.models import Province

    counter = 0

    def _create(name: str | None = None):
        nonlocal counter
        counter += 1
        province = Province(
            name=name if name is not None else f"استان آزمایشی {counter}"
        )
        db_session.add(province)
        db_session.commit()
        db_session.refresh(province)
        return province

    return _create


@pytest.fixture
def create_city(db_session, create_province):
    """Create a Province first if needed, then persist a City linked to it."""
    from app.modules.workshops.models import City

    def _create(name: str = "تهران", province=None):
        if province is None:
            province = create_province()
        city = City(name=name, province_id=province.id)
        db_session.add(city)
        db_session.commit()
        db_session.refresh(city)
        return city

    return _create
