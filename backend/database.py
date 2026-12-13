from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.config import get_settings

settings = get_settings()

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def ensure_schema_columns(target_engine=None):
    """Non-destructive schema sync adding new columns if upgrading an existing DB."""
    eng = target_engine or engine
    inspector = inspect(eng)
    if "users" not in inspector.get_table_names():
        return
    existing_cols = {col["name"] for col in inspector.get_columns("users")}
    statements = []
    if "firebase_uid" not in existing_cols:
        statements.append("ALTER TABLE users ADD COLUMN firebase_uid VARCHAR(128)")
    if "email_verified" not in existing_cols:
        statements.append("ALTER TABLE users ADD COLUMN email_verified BOOLEAN NOT NULL DEFAULT FALSE")
    if "is_verified" not in existing_cols:
        statements.append("ALTER TABLE users ADD COLUMN is_verified BOOLEAN NOT NULL DEFAULT TRUE")
    if "auth_provider" not in existing_cols:
        statements.append("ALTER TABLE users ADD COLUMN auth_provider VARCHAR(64) NOT NULL DEFAULT 'password'")
    if statements:
        with eng.begin() as conn:
            for stmt in statements:
                conn.execute(text(stmt))
            if "firebase_uid" not in existing_cols:
                conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_firebase_uid ON users (firebase_uid)"))


def get_db():
    """FastAPI dependency yielding a scoped SQLAlchemy database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
