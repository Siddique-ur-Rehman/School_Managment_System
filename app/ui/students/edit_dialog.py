import logging

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QDialog, QLabel, QMessageBox, QVBoxLayout,QWidget

from app.core.paths import get_paths
from app.services import student_update
from app.ui.students.admission_page import AdmissionPage


class EditForm(AdmissionPage):
    """The admission form, filled with an existing student."""

    def __init__(self, engine, student, dialog):
        super().__init__(engine)
        self.student, self.dialog, self.removed = student, dialog, False
        form = self.layout().itemAt(0).layout()
        for box in (self.session_box, self.section_box):
            form.setRowVisible(box, False)
        self.findChild(QLabel, "title").setText(f"Edit {student['admission_no']}")
        for key in ("name", "guardian_name","cnic", "phone", "address", "previous_school"):
            getattr(self, key).setText(student[key] or "")
        self.gender.setCurrentText(student["gender"])
        self.relation.setCurrentText(student["relation"])
        for box, key in ((self.date_of_birth, "date_of_birth"),
                         (self.admission_date, "admission_date")):
            day = student[key]
            box.setDate(QDate(day.year, day.month, day.day))
        if student["photo_path"]:
            pixmap = QPixmap(str(get_paths().root / student["photo_path"]))
            if not pixmap.isNull():
                self.preview.setPixmap(pixmap.scaled(
                    self.preview.size(), Qt.AspectRatioMode.KeepAspectRatio))

    def remove_photo(self):
        super().remove_photo()
        self.removed = True

    def save(self):
        data = {key: getattr(self, key).text() for key in
                ("name", "guardian_name","cnic", "phone", "address", "previous_school")}
        data.update(gender=self.gender.currentText(), relation=self.relation.currentText(),
                    date_of_birth=self.date_of_birth.date().toPython(),
                    admission_date=self.admission_date.date().toPython())
        try:
            student_update.update_student(self.engine, get_paths(), self.student["id"],
                                          data, self.photo, self.removed)
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("Update failed")
            QMessageBox.critical(self, "Error", "Could not save. See the log file.")
            return
        self.dialog.accept()
    def showEvent(self, event):
        QWidget.showEvent(self, event)  # no class choice while editing


class EditDialog(QDialog):
    def __init__(self, engine, student, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Student")
        self.resize(700, 500)
        QVBoxLayout(self).addWidget(EditForm(engine, student, self))