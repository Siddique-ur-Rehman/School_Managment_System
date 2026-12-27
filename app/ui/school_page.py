import logging
from pathlib import Path

from PySide6.QtWidgets import (QFileDialog, QFormLayout, QLineEdit, QMessageBox, QPushButton,
                               QWidget)

from app.core.paths import get_paths
from app.services import school_service


class SchoolPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        form = QFormLayout(self)
        self.fields = {key: QLineEdit() for key in ("name", "address", "phone")}
        for key, box in self.fields.items():
            box.setText(school_service.get_school(engine)[key])
            form.addRow(f"School {key}", box)
        for text, action in (("Save details", self.save), ("Upload logo", self.upload)):
            button = QPushButton(text)
            button.clicked.connect(action)
            form.addRow(button)

    def _run(self, action, message):
        try:
            action()
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("School settings failed")
            QMessageBox.critical(self, "Error", "Could not save. See the log file.")
            return
        QMessageBox.information(self, "Saved", message)

    def save(self):
        self._run(lambda: school_service.save_school(
            self.engine, *(box.text() for box in self.fields.values())), "School details saved.")

    def upload(self):
        path, _ = QFileDialog.getOpenFileName(self, "School logo", "", "Images (*.png *.jpg *.jpeg)")
        if path:
            self._run(lambda: school_service.save_logo(get_paths(), Path(path)), "Logo saved.")