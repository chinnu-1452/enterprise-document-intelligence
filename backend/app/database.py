from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from backend.app.config import settings
from backend.app.utils.logging import logger

# Configure connect args for SQLite
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Dependency that provides a transactional database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Initialize database tables according to defined ORM models."""
    settings.ensure_directories()
    # Import all models to ensure they are registered with Base.metadata
    from backend.app.models import db_models  # noqa: F401

    logger.info("Creating database tables if not existing...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialized successfully.")
