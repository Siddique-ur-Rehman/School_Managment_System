import logging

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QFormLayout, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QVBoxLayout, QWidget)

from app.core.paths import get_paths
from app.services import class_service, dmc_service as service, exam_service, school_service
from app.ui.fees.fees_page import fill_box, fill_table, make_table, try_save


class DmcPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine, self.cards = engine, []
        layout = QVBoxLayout(self)
        title = QLabel("DMC / Result Cards")
        title.setObjectName("title")
        layout.addWidget(title)
        form = QFormLayout()
        self.exam_box, self.section_box, self.student_box = QComboBox(), QComboBox(), QComboBox()
        self.remark = QLineEdit()
        form.addRow("Exam", self.exam_box)
        form.addRow("Class - Section", self.section_box)
        form.addRow("Student", self.student_box)
        form.addRow("Remarks", self.remark)
        layout.addLayout(form)
        for text, action in (("Save remarks", self.save_remark),
                             ("Open this student's DMC", lambda: self.open_pdf(False)),
                             ("Open DMCs of whole class", lambda: self.open_pdf(True))):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, a=action: a())
            layout.addWidget(button)
        layout.addWidget(QLabel("Result history of this student"))
        self.table = make_table(["Session", "Exam", "%", "Grade", "Result"])
        layout.addWidget(self.table)
        self.exam_box.currentIndexChanged.connect(self.load_students)
        self.section_box.currentIndexChanged.connect(self.load_students)
        self.student_box.currentIndexChanged.connect(self.show_student)

    def showEvent(self, event):
        super().showEvent(event)
        fill_box(self.exam_box, exam_service.exams(self.engine))
        fill_box(self.section_box, class_service.sections(self.engine))
        self.load_students()

    def load_students(self):
        try:
            self.cards = service.cards(
                self.engine, self.exam_box.currentData(), self.section_box.currentData())
        except ValueError:
            self.cards = []
        fill_box(self.student_box,
                 [(c["student_id"], f"{c['name']} ({c['number']})") for c in self.cards])
        self.show_student()

    def current(self):
        wanted = self.student_box.currentData()
        return next((c for c in self.cards if c["student_id"] == wanted), None)

    def show_student(self):
        card = self.current()
        self.remark.setText(card["remark"] if card else "")
        fill_table(self.table, service.history(self.engine, card["student_id"]) if card else [])

    def save_remark(self):
        card = self.current()
        if try_save(self, lambda: service.save_remark(
                self.engine, self.exam_box.currentData(),
                card and card["student_id"], self.remark.text())):
            card["remark"] = self.remark.text().strip()
            QMessageBox.information(self, "Saved", "Remarks saved.")

    def open_pdf(self, whole_class):
        self.load_students()
        chosen = self.cards if whole_class else [c for c in [self.current()] if c]
        try:
            path = service.dmc_pdf(get_paths(), school_service.get_school(self.engine), chosen)
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("DMC failed")
            QMessageBox.critical(self, "Error", "Could not create the PDF. Close it if open.")
            return
        skipped = sum(c["status"] == "Incomplete" for c in chosen)
        if skipped:
            QMessageBox.information(self, "Skipped", f"{skipped} incomplete results skipped.")
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.information(self, "Saved", f"Saved to:\n{path}")