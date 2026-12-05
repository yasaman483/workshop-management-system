import os
os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def valid_user_data():
    return {
        "first_name": "علی",
        "last_name": "رضایی",
        "phone": "09121234567",
        "password": "Passw0rd1",
    }


@pytest.fixture
def db_session():
    from app.db.base import Base
    import app.modules.auth.models

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    from sqlalchemy import CheckConstraint

    removed_constraints = []
    for table in Base.metadata.tables.values():
        for constraint in list(table.constraints):
            if (
                isinstance(constraint, CheckConstraint)
                and "INTERVAL" in str(constraint.sqltext).upper()
            ):
                table.constraints.remove(constraint)
                removed_constraints.append((table, constraint))

    try:
        Base.metadata.create_all(engine)
        TestingSession = sessionmaker(
            bind=engine,
            autoflush=False,
            expire_on_commit=False,
        )
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()
    finally:
        try:
            Base.metadata.drop_all(engine)
        finally:
            for table, constraint in removed_constraints:
                table.constraints.add(constraint)
            engine.dispose()



@pytest.fixture
def create_user(db_session):
    from app.modules.auth.models import User, UserRole
    from app.core.security import hash_password

    def _create(
        phone="09121234567",
        password="Passw0rd1",
        role=UserRole.CUSTOMER,
        is_active=True,
        first_name="علی",
        last_name="رضایی",
    ):
        user = User(
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            password_hash=hash_password(password),
            role=role,
            is_active=is_active,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    return _create


@pytest.fixture
def client(db_session):
    from app.main import app
    from app.db.session import get_db

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client
    app.dependency_overrides.clear()