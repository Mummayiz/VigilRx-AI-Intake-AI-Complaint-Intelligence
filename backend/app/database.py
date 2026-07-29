"""Database engine, session management and declarative base.

Uses SQLAlchemy 2.x with a synchronous engine wrapped for FastAPI dependency
injection. PostgreSQL is the target database (see DATABASE_URL).
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

def _build_engine():
    """Create the SQLAlchemy engine, adapting args to the backend in use.

    SQLite (the zero-config default) uses a different pool that does not accept
    ``pool_size`` / ``max_overflow``; PostgreSQL benefits from connection
    pooling and pre-ping to survive idle timeouts.
    """
    url = settings.database_url
    echo = settings.debug and settings.environment == "development"
    if url.startswith("sqlite"):
        return create_engine(
            url,
            connect_args={"check_same_thread": False},
            echo=echo,
            future=True,
        )
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
        echo=echo,
        future=True,
    )


engine = _build_engine()

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a scoped DB session and closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables if they do not exist.

    For real deployments prefer Alembic migrations; this is a convenience for
    local development and first-run bootstrapping.
    """
    # Import models so they are registered on the metadata before create_all.
    from app.models import complaint  # noqa: F401

    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables ensured/created successfully.")
    except Exception as exc:  # pragma: no cover - startup diagnostics
        logger.error("Failed to initialise database: %s", exc)
        raise
