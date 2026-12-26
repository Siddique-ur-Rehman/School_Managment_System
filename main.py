import logging
import sys

from sqlalchemy import text

from app.core.logging_config import setup_logging
from app.core.paths import get_paths
from app.database.connection import create_db_engine


def main() -> int:
    paths = get_paths()
    try:
        paths.ensure()
        setup_logging(paths.log_file)
        engine = create_db_engine(paths.database_file)
        with engine.connect() as connection:
            result = connection.execute(text("PRAGMA quick_check")).scalar_one()
        engine.dispose()
        if result != "ok":
            raise RuntimeError(f"Database check failed: {result}")
    except Exception as error:
        logging.exception("Startup failed")
        print(f"Could not start: {error}\nData folder: {paths.root}")
        return 1
    logging.info("Application started")
    print(f"OK. Data folder: {paths.root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())