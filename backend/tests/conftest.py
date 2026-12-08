import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

os.environ.setdefault("AI_ENABLED", "false")
os.environ.setdefault("AI_PROVIDER", "openai")
from app.models.entities import Base
from app.database.session import get_db
from app.database.bootstrap import bootstrap
from app.main import app


@pytest.fixture
def db():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url or "test" not in url.split("?")[0].rsplit("/", 1)[-1]:
        pytest.fail("TEST_DATABASE_URL must point to an isolated PostgreSQL database whose name contains 'test'")
    engine = create_engine(url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as session:
        bootstrap(session)
        yield session
        session.rollback()
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def client(db):
    def override():
        try:
            yield db
        finally:
            db.rollback()
    app.dependency_overrides[get_db] = override
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def csrf(client):
    return {"X-CSRF-Token": client.cookies.get("campus_csrf", "")}
