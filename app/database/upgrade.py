import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect

from app.core.paths import AppPaths
from app.database.connection import create_db_engine
from app.services.backup_service import create_backup

PROJECT = Path(__file__).resolve().parents[2]


def upgrade_database(paths: AppPaths) -> None:
    """Back up, migrate and verify. Does nothing if already up to date."""
    config = Config()
    config.set_main_option("script_location", str(PROJECT / "app/database/migrations"))
    scripts = ScriptDirectory.from_config(config)
    engine = create_db_engine(paths.database_file)
    try:
        with engine.connect() as connection:
            current = MigrationContext.configure(connection).get_current_revision()
            has_data = bool(inspect(connection).get_table_names())
        if current == scripts.get_current_head():
            return
        if current and current not in {s.revision for s in scripts.walk_revisions()}:
            raise RuntimeError("This data was saved by a newer version. Install the latest version.")
        backup = create_backup(paths, "premigration") if has_data else None
        try:
            command.upgrade(config, "head")
            with engine.connect() as connection:
                ok = connection.exec_driver_sql("PRAGMA quick_check").scalar_one() == "ok"
                if not ok or connection.exec_driver_sql("PRAGMA foreign_key_check").first():
                    raise RuntimeError("Database check failed after upgrade.")
        except Exception as error:
            raise RuntimeError(f"Database upgrade failed. Backup kept at: {backup}") from error
        logging.info("Database upgraded from %s", current)
    finally:
        engine.dispose()


def known_revisions() -> set:
    """Database versions this application understands."""
    config = Config()
    config.set_main_option("script_location", str(PROJECT / "app/database/migrations"))
    return {None} | {s.revision for s in ScriptDirectory.from_config(config).walk_revisions()}