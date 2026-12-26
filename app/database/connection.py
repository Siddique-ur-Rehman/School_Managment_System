from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL, Engine
from sqlalchemy.orm import Session


def create_db_engine(database_file: Path) -> Engine:
    engine = create_engine(URL.create("sqlite", database=str(database_file)))

    @event.listens_for(engine, "connect")
    def set_pragmas(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=FULL")
        cursor.close()

    return engine


@contextmanager
def session_scope(engine: Engine):
    """Commit if everything succeeds, otherwise roll everything back."""
    with Session(engine) as session, session.begin():
        yield session