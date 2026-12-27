import logging

from PySide6.QtWidgets import (QFormLayout, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QWidget)

from app.services import auth_service


class SettingsPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QFormLayout(self)
        title = QLabel("Change Password")
        title.setObjectName("title")
        layout.addRow(title)
        self.boxes = []
        for label in ("Current password", "New password", "Confirm new password"):
            box = QLineEdit()
            box.setEchoMode(QLineEdit.EchoMode.Password)
            box.setMaximumWidth(320)
            layout.addRow(label, box)
            self.boxes.append(box)
        button = QPushButton("Save password")
        button.setMaximumWidth(320)
        button.clicked.connect(self.save)
        layout.addRow(button)

    def save(self):
        old, new, confirm = (box.text() for box in self.boxes)
        try:
            if new != confirm:
                raise ValueError("New passwords do not match.")
            auth_service.change_password(self.engine, old, new)
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("Password change failed")
            QMessageBox.critical(self, "Error", "Could not change the password. See the log file.")
            return
        for box in self.boxes:
            box.clear()
        QMessageBox.information(self, "Saved", "Password changed.")