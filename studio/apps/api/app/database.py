from pathlib import Path

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

def normalize_database_url(raw: str) -> str:
    """Los proveedores suelen entregar postgres:// o postgresql://; SQLAlchemy necesita el driver psycopg."""
    for prefix in ("postgres://", "postgresql://"):
        if raw.startswith(prefix):
            return "postgresql+psycopg://" + raw[len(prefix):]
    return raw


DATABASE_URL = normalize_database_url(settings.database_url)
url = make_url(DATABASE_URL)
connect_args = {}
if url.get_backend_name() == "sqlite":
    connect_args = {"check_same_thread": False, "timeout": 30}
    if url.database and url.database != ":memory:":
        database_path = Path(url.database)
        if not database_path.is_absolute():
            database_path = Path.cwd() / database_path
        database_path.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    future=True,
)

if url.get_backend_name() == "sqlite":
    @event.listens_for(engine, "connect")
    def set_sqlite_pragmas(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


# Columnas agregadas después de la primera versión. create_all no modifica tablas existentes,
# así que una base creada antes del login las recibe aquí, sin perder datos.
LEGACY_COLUMNS = {
    "campaign_drafts": {
        "organization_id": "INTEGER REFERENCES organizations(id)",
        "created_by_user_id": "INTEGER REFERENCES users(id)",
        "source": "VARCHAR(60) NOT NULL DEFAULT 'manual'",
        "agent_output": "TEXT",
    },
}


def upgrade_schema(target: Engine) -> list[str]:
    added = []
    inspector = inspect(target)
    with target.begin() as connection:
        for table, columns in LEGACY_COLUMNS.items():
            if not inspector.has_table(table):
                continue
            existing = {column["name"] for column in inspector.get_columns(table)}
            for name, ddl in columns.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
                    added.append(f"{table}.{name}")
    return added


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
