from pathlib import Path
import re
import time
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base

from .config_logs import setup_logging

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "smart_travel.db"

DATABASE_URL = f"sqlite:///{DB_PATH}"
logger = setup_logging()

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)


def normalize_sql_for_log(statement: str) -> str:
    statement = re.sub(r"'(?:''|[^'])*'", "'?'", statement)
    statement = re.sub(r"\b\d+(?:\.\d+)?\b", "?", statement)
    return " ".join(statement.split())[:1000]


@event.listens_for(engine, "before_cursor_execute")
def start_query_timer(
    _connection,
    _cursor,
    _statement,
    _parameters,
    context,
    _executemany,
):
    if context is not None:
        context._smart_travel_query_started = time.perf_counter()


@event.listens_for(engine, "after_cursor_execute")
def log_query(
    _connection,
    _cursor,
    statement,
    _parameters,
    context,
    _executemany,
):
    started = getattr(context, "_smart_travel_query_started", None)
    duration_ms = (time.perf_counter() - started) * 1000 if started else 0
    logger.debug(
        "Consulta SQL | duracion_ms=%.2f | sql=%s",
        duration_ms,
        normalize_sql_for_log(statement),
    )


@event.listens_for(engine, "handle_error")
def log_query_error(exception_context):
    statement = exception_context.statement or ""
    logger.error(
        "Error en consulta SQL | error_tipo=%s | sql=%s",
        type(exception_context.original_exception).__name__,
        normalize_sql_for_log(statement),
    )


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()