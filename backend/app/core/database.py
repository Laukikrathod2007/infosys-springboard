"""
Database Engine & Session Management
Initializes SQLAlchemy ORM connections for both:
1. Clinical Platform Database (artery_platform.db): Cases, Preprocessing, Stenosis Analysis, Reports.
2. Dedicated Auth & OAuth Database (auth_users.db): Clinicians, Passwords, RBAC, Google Sign-In records.
"""

from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from backend.app.core.config import settings

# SQLite connection arguments for multithreaded requests
connect_args = {"check_same_thread": False}

# 1. Main Clinical Database Engine
engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args if settings.DATABASE_URL.startswith("sqlite") else {},
    pool_pre_ping=True
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 2. Dedicated Auth & Google Sign-In Database Engine (Separate DB)
auth_engine = create_engine(
    settings.AUTH_DATABASE_URL,
    connect_args=connect_args if settings.AUTH_DATABASE_URL.startswith("sqlite") else {},
    pool_pre_ping=True
)
AuthSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=auth_engine)
AuthBase = declarative_base()

def ensure_schema(bind_engine, base) -> None:
    """
    Creates missing tables and reconciles tables created by an older version of the models.

    - Empty table with a different column set: dropped and recreated.
    - Table holding rows: missing columns are added (nullable); nothing is dropped.
    This is a safety net for upgrades of the bundled SQLite files. Use Alembic migrations
    for production PostgreSQL deployments.
    """
    from sqlalchemy import inspect, text

    base.metadata.create_all(bind=bind_engine)
    inspector = inspect(bind_engine)
    for table in base.metadata.sorted_tables:
        existing = {col["name"] for col in inspector.get_columns(table.name)}
        wanted = {col.name for col in table.columns}
        if existing == wanted:
            continue
        with bind_engine.begin() as conn:
            row_count = conn.execute(text(f'SELECT COUNT(*) FROM "{table.name}"')).scalar() or 0
            if row_count == 0:
                table.drop(conn)
                table.create(conn)
                continue
            for column in table.columns:
                if column.name not in existing:
                    column_type = column.type.compile(dialect=bind_engine.dialect)
                    conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{column.name}" {column_type}'))


def get_db() -> Generator:
    """Dependency injection yield for clinical platform database."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_auth_db() -> Generator:
    """Dependency injection yield for dedicated Auth database."""
    auth_db = AuthSessionLocal()
    try:
        yield auth_db
    finally:
        auth_db.close()
