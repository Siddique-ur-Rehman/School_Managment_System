from alembic import context

from app.core.paths import get_paths
from app.database import models  # noqa: F401  (registers the tables)
from app.database.base import Base
from app.database.connection import create_db_engine

paths = get_paths()
paths.ensure()
engine = create_db_engine(paths.database_file)

with engine.connect() as connection:
    # SQLite rebuilds tables during some changes, so check foreign keys at the end.
    connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
    connection.commit()
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
        if connection.exec_driver_sql("PRAGMA foreign_key_check").first():
            raise RuntimeError("Migration broke a foreign key")
engine.dispose()