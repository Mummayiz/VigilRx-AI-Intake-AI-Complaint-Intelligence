"""Pytest fixtures.

Provides:
  * an in-memory SQLite database wired into the FastAPI `get_db` dependency, and
  * an autouse fixture that swaps the Groq-backed LLM singleton for a
    deterministic fake so no API key / network is required.
"""
import os

import pytest

# Ensure config validation passes without a real key before app import.
os.environ.setdefault("GROQ_API_KEY", "test-key")

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.services import llm as llm_module  # noqa: E402
from app.workflow import nodes as nodes_module  # noqa: E402
from app.services import complaint_service as svc_module  # noqa: E402
from tests.fake_llm import FakeLLM  # noqa: E402


@pytest.fixture()
def db_session():
    """Fresh in-memory SQLite DB per test, shared via StaticPool."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(engine)
    session = TestSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


@pytest.fixture()
def client(db_session):
    """TestClient with the DB dependency overridden to the test session."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    """Replace the real LLM singleton everywhere it is referenced."""
    fake = FakeLLM()
    monkeypatch.setattr(llm_module, "llm_client", fake)
    monkeypatch.setattr(nodes_module, "llm_client", fake)
    monkeypatch.setattr(svc_module, "llm_client", fake)
    return fake
