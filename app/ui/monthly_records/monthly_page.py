import logging

from PySide6.QtCore import QDate, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QDateEdit, QFormLayout, QHeaderView, QLabel,
                               QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget)

from app.core.paths import get_paths
from app.services import (class_service, exam_service, export_service, monthly_service as service,
                          promotion_service, school_service)
from app.ui.fees.fees_page import fill_box, fill_table, make_table, try_save


class MonthlyPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        title = QLabel("Monthly Student Records")
        title.setObjectName("title")
        layout.addWidget(title)
        form = QFormLayout()
        self.session_box, self.section_box, self.student_box = QComboBox(), QComboBox(), QComboBox()
        self.month = QDateEdit(QDate.currentDate())
        self.month.setDisplayFormat("MM-yyyy")
        self.exam_box = QComboBox()
        self.ratings = {key: QComboBox() for key in ("homework", "participation", "behaviour")}
        self.comment = QLineEdit()
        for label, widget in (("Session", self.session_box), ("Class - Section", self.section_box),
                              ("Student", self.student_box), ("Month", self.month),
                              ("Monthly test", self.exam_box),
                              ("Homework", self.ratings["homework"]),
                              ("Participation", self.ratings["participation"]),
                              ("Behaviour", self.ratings["behaviour"]),
                              ("Teacher comment", self.comment)):
            form.addRow(label, widget)
        for box in self.ratings.values():
            box.addItems(service.RATINGS)
        layout.addLayout(form)
        for text, action in (("Save record", self.save),
                             ("Open monthly report (PDF)", lambda: self.open_pdf(False)),
                             ("Open month comparison (PDF)", lambda: self.open_pdf(True))):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, a=action: a())
            layout.addWidget(button)
        self.table = make_table(["Month", "Attendance", "Test", "Homework", "Participation",
                                 "Behaviour", "Fee"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table)
        self.session_box.currentIndexChanged.connect(self.load_students)
        self.section_box.currentIndexChanged.connect(self.load_students)
        self.student_box.currentIndexChanged.connect(self.load_record)
        self.month.dateChanged.connect(self.load_record)

    def showEvent(self, event):
        super().showEvent(event)
        fill_box(self.session_box, class_service.sessions(self.engine))
        fill_box(self.section_box, class_service.sections(self.engine))
        fill_box(self.exam_box, [(0, "No test")] + exam_service.exams(self.engine))
        self.load_students()

    def load_students(self):
        fill_box(self.student_box, promotion_service.students_in(
            self.engine, self.session_box.currentData(), self.section_box.currentData()))
        self.load_record()

    def key(self):
        return (self.session_box.currentData(), self.student_box.currentData())

    def period(self):
        return self.month.date().toString("yyyy-MM")

    def load_record(self):
        record, rows = None, []
        if self.key()[1]:
            record = service.get_record(self.engine, *self.key(), self.period())
            rows = service.comparison(self.engine, *self.key())[2]
        self.exam_box.setCurrentIndex(
            max(self.exam_box.findData((record or {}).get("exam_id") or 0), 0))
        for name, box in self.ratings.items():
            box.setCurrentText(record[name] if record else "Good")
        self.comment.setText(record["comment"] if record else "")
        fill_table(self.table, rows)

    def save(self):
        data = {name: box.currentText() for name, box in self.ratings.items()}
        data.update(exam_id=self.exam_box.currentData() or None,
                    comment=self.comment.text().strip())
        if try_save(self, lambda: service.save_record(
                self.engine, *self.key(), self.period(), data)):
            QMessageBox.information(self, "Saved", "Monthly record saved.")
            self.load_record()

    def open_pdf(self, compare):
        try:
            if compare:
                title, headers, rows = service.comparison(self.engine, *self.key())
            else:
                title, headers, rows = service.report(self.engine, *self.key(), self.period())
            path = export_service.to_pdf(
                get_paths(), school_service.get_school(self.engine), title, headers, rows)
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("Monthly report failed")
            QMessageBox.critical(self, "Error", "Could not create the PDF. See the log file.")
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.information(self, "Saved", f"Saved to:\n{path}")