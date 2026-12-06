import pytest
from fastapi.testclient import TestClient
from sqlalchemy import CheckConstraint, create_engine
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
