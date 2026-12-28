import logging

from PySide6.QtCore import QDate, QTime, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QDateEdit, QFormLayout, QLabel, QMessageBox,
                               QPlainTextEdit, QPushButton, QTimeEdit, QVBoxLayout, QWidget)

from app.core.paths import get_paths
from app.services import class_service, datesheet_service as service, exam_service, school_service
from app.ui.fees.fees_page import fill_box, fill_table, make_table, try_save


class DateSheetPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        title = QLabel("Date Sheets")
        title.setObjectName("title")
        layout.addWidget(title)
        form = QFormLayout()
        self.exam_box, self.class_box, self.paper_box = QComboBox(), QComboBox(), QComboBox()
        self.day = QDateEdit(QDate.currentDate())
        self.day.setCalendarPopup(True)
        self.day.setDisplayFormat("dd-MM-yyyy")
        self.start, self.end = QTimeEdit(QTime(9, 0)), QTimeEdit(QTime(12, 0))
        self.notes = QPlainTextEdit()
        self.notes.setMaximumHeight(70)
        for label, widget in (("Exam", self.exam_box), ("Class", self.class_box),
                              ("Subject", self.paper_box), ("Date", self.day),
                              ("Start time", self.start), ("End time", self.end),
                              ("Instructions", self.notes)):
            form.addRow(label, widget)
        layout.addLayout(form)
        for text, action in (("Save subject time", self.save_time),
                             ("Save instructions", self.save_notes),
                             ("Open PDF to print", self.open_pdf)):
            button = QPushButton(text)
            button.clicked.connect(action)
            layout.addWidget(button)
        self.table = make_table(["Date", "Day", "Subject", "Starts", "Ends"])
        layout.addWidget(self.table)
        self.exam_box.currentIndexChanged.connect(self.load)
        self.class_box.currentIndexChanged.connect(self.load)

    def showEvent(self, event):
        super().showEvent(event)
        fill_box(self.exam_box, exam_service.exams(self.engine))
        fill_box(self.class_box, class_service.classes(self.engine))
        self.load()

    def ids(self):
        return self.exam_box.currentData(), self.class_box.currentData()

    def load(self):
        fill_box(self.paper_box, service.paper_choices(self.engine, *self.ids()))
        self.notes.setPlainText(service.instructions(self.engine, self.exam_box.currentData()))
        self.show_rows()

    def show_rows(self):
        try:
            rows = service.date_sheet(self.engine, *self.ids())[2]
        except ValueError:
            rows = []
        fill_table(self.table, rows)

    def save_time(self):
        if try_save(self, lambda: service.schedule(
                self.engine, self.paper_box.currentData(), self.day.date().toPython(),
                self.start.time().toPython(), self.end.time().toPython())):
            self.show_rows()

    def save_notes(self):
        if try_save(self, lambda: service.save_instructions(
                self.engine, self.exam_box.currentData(), self.notes.toPlainText())):
            QMessageBox.information(self, "Saved", "Instructions saved.")

    def open_pdf(self):
        try:
            path = service.date_sheet_pdf(self.engine, get_paths(),
                                          school_service.get_school(self.engine), *self.ids())
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("Date sheet failed")
            QMessageBox.critical(self, "Error", "Could not create the PDF. See the log file.")
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.information(self, "Saved", f"Saved to:\n{path}")