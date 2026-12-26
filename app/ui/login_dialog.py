import logging

from PySide6.QtWidgets import (QDialog, QFormLayout, QLineEdit, QMessageBox,
                               QPushButton)

from app.services import auth_service


class LoginDialog(QDialog):
    """Creates the administrator on first launch, otherwise logs in."""

    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        self.setup = not auth_service.admin_exists(engine)
        self.setWindowTitle("Create Administrator" if self.setup else "Login")
        self.setMinimumWidth(360)

        layout = QFormLayout(self)
        self.username = QLineEdit()
        self.password = self._password_box()
        layout.addRow("Username", self.username)
        layout.addRow("Password", self.password)
        if self.setup:
            self.confirm = self._password_box()
            layout.addRow("Confirm password", self.confirm)
        button = QPushButton("Create" if self.setup else "Login")
        button.setDefault(True)
        button.clicked.connect(self.submit)
        layout.addRow(button)

    def _password_box(self) -> QLineEdit:
        box = QLineEdit()
        box.setEchoMode(QLineEdit.EchoMode.Password)
        return box

    def submit(self):
        username, password = self.username.text(), self.password.text()
        try:
            if self.setup:
                if password != self.confirm.text():
                    raise ValueError("Passwords do not match.")
                auth_service.create_admin(self.engine, username, password)
            elif not auth_service.login(self.engine, username, password):
                raise ValueError("Wrong username or password.")
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("Login failed")
            QMessageBox.critical(self, "Error", "Something went wrong. See the log file.")
            return
        self.accept()