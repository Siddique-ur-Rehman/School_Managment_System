import logging

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from app.services import report_service, student_query,promotion_service,school_service
from app.ui.students.edit_dialog import EditDialog
from app.ui.students.history_dialog import HistoryDialog
from PySide6.QtWidgets import (QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel,
                               QMessageBox, QPushButton)

from app.core.paths import get_paths



class ProfileDialog(QDialog):
    def __init__(self, engine, student: dict, parent=None):
        super().__init__(parent)
        self.engine, self.student = engine, student
        self.setWindowTitle(f"Student Profile - {student['admission_no']}")
        layout = QHBoxLayout(self)

        photo = QLabel("No photo")
        photo.setObjectName("photo")
        photo.setFixedSize(180, 240)
        photo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if student["photo_path"]:
            pixmap = QPixmap(str(get_paths().root / student["photo_path"]))
            if pixmap.isNull():
                photo.setText("Photo file missing")
            else:
                photo.setPixmap(pixmap.scaled(photo.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                              Qt.TransformationMode.SmoothTransformation))
        layout.addWidget(photo)

        form = QFormLayout()
        for label, key in (("Name", "name"), ("Gender", "gender"),
                           ("Date of birth", "date_of_birth"), ("Guardian", "guardian_name"),
                           ("Relation", "relation"), ("Phone", "phone"), ("Address", "address"),
                           ("Previous school", "previous_school"),
                           ("Admission date", "admission_date")):
            value = student[key]
            if hasattr(value, "strftime"):
                value = value.strftime("%d-%m-%Y")
            text = QLabel(value or "-")
            text.setTextFormat(Qt.TextFormat.PlainText)
            form.addRow(f"{label}:", text)
        self.status = QComboBox()
        past = promotion_service.history(engine, student["id"])
        form.addRow("Class history:", QLabel("\n".join(past) or "-"))
        self.status.addItems(student_query.STATUSES)
        self.status.setCurrentText(student["status"])
        form.addRow("Status:", self.status)
        save = QPushButton("Save status")
        save.clicked.connect(self.save_status)
        form.addRow(save)
        for text, action in (("Edit details", self.edit), ("Admission form (PDF)", self.print_form),("Fee and attendance history", self.show_history)):
            button = QPushButton(text)
            button.clicked.connect(action)
            form.addRow(button)
        layout.addLayout(form)

    def show_history(self):
        HistoryDialog(self.engine, self.student["id"], self).exec()

    def edit(self):
        if EditDialog(self.engine, self.student, self).exec():
            self.accept()

    def print_form(self):
        try:
            path = report_service.admission_form(
            get_paths(), self.student, school_service.get_school(self.engine))
        except Exception:
            logging.exception("Admission form failed")
            QMessageBox.critical(self, "Error", "Could not create the PDF. Close it if it is open.")
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.information(self, "Saved", f"PDF saved to:\n{path}")

    def save_status(self):
        new = self.status.currentText()
        if new == self.student["status"]:
            return
        answer = QMessageBox.question(self, "Confirm", f"Change status to {new}?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            student_query.set_status(self.engine, self.student["id"], new)
        except Exception:
            logging.exception("Status change failed")
            QMessageBox.critical(self, "Error", "Could not save. See the log file.")
            return
        self.accept()