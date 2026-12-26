import logging
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from app.core.logging_config import setup_logging
from app.core.paths import get_paths
from app.database.connection import create_db_engine
from app.ui.login_dialog import LoginDialog


def main() -> int:
    app = QApplication(sys.argv)
    paths = get_paths()
    try:
        paths.ensure()
        setup_logging(paths.log_file)
        engine = create_db_engine(paths.database_file)
        dialog = LoginDialog(engine)
    except Exception as error:
        logging.exception("Startup failed")
        QMessageBox.critical(None, "Could not start", f"{error}\n\nData folder: {paths.root}")
        return 1
    if dialog.exec():
        logging.info("Administrator logged in")
        QMessageBox.information(None, "School Management", "Login successful.")
    engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())