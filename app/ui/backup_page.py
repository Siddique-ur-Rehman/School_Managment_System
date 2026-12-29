import logging
from pathlib import Path

from PySide6.QtWidgets import (QApplication, QFileDialog, QLabel, QMessageBox, QPushButton,
                               QVBoxLayout, QWidget)

from app.core.paths import get_paths
from app.core.version import APP_VERSION
from app.services import backup_service, restore_service


class BackupPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        folder = get_paths().root / "backups"
        info = QLabel(f"Application version {APP_VERSION}\nAutomatic daily backups are kept in:"
                      f"\n{folder}\nAlso copy a backup to a USB drive regularly.")
        info.setWordWrap(True)
        layout.addWidget(info)
        for text, action in (("Back up now", self.backup_now),
                             ("Back up to USB drive", self.backup_usb),
                             ("Restore from a backup", self.restore)):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, a=action: a())
            layout.addWidget(button)
        layout.addStretch()

    def _run(self, action):
        try:
            return action()
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
        except Exception:
            logging.exception("Backup or restore failed")
            QMessageBox.critical(self, "Error", "It did not work. Close any open school PDF or "
                                 "Excel files and try again. See the log file.")

    def backup_now(self):
        path = self._run(lambda: backup_service.create_backup(get_paths()))
        if path:
            QMessageBox.information(self, "Backup complete", str(path))

    def backup_usb(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose the USB drive")
        if folder:
            path = self._run(lambda: restore_service.copy_backup(get_paths(), Path(folder)))
            if path:
                QMessageBox.information(self, "Backup complete", f"Saved and checked:\n{path}")

    def restore(self):
        chosen, _ = QFileDialog.getOpenFileName(
            self, "Choose a backup", str(get_paths().root / "backups"), "Backup (*.zip)")
        if not chosen:
            return
        manifest = self._run(lambda: restore_service.check_backup(Path(chosen)))
        if not manifest:
            return
        question = (f"Restore the backup made on {manifest['created'][:16].replace('T', ' ')}?\n\n"
                    "Records entered after that time will be removed from the application. "
                    "A safety backup of the current data is made first.\n"
                    "The password will be the one used at that time.")
        if QMessageBox.question(self, "Restore", question) != QMessageBox.StandardButton.Yes:
            return
        safety = self._run(lambda: restore_service.restore_backup(
            get_paths(), self.engine, Path(chosen)))
        if safety:
            QMessageBox.information(self, "Restored", "Restore complete. The application will "
                                    "now close. Please open it again.")
            QApplication.quit()