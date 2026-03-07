"""
Database configuration and session management
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import warnings

from app.core.config import settings

# Verify database type
db_url_lower = settings.DATABASE_URL.lower()
is_sqlite = "sqlite" in db_url_lower
is_mysql = "mysql" in db_url_lower or "mariadb" in db_url_lower

if is_sqlite:
    warnings.warn(
        f"WARNING: SQLite detected in DATABASE_URL: {settings.DATABASE_URL}\n"
        "Mock data requires MySQL. Please set database.url to MySQL in config.yaml.",
        UserWarning
    )

# Connection args based on database type
connect_args = {}
if is_sqlite:
    # SQLite specific connection args
    connect_args = {"check_same_thread": False}
elif is_mysql:
    # MariaDB/MySQL connection args
    connect_args = {"charset": "utf8mb4"}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=settings.DEBUG,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Dependency to get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

