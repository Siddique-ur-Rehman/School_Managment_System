import logging

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (QComboBox, QDateEdit, QFormLayout, QLabel, QMessageBox,
                               QPushButton, QTableWidgetItem, QVBoxLayout, QWidget)

from app.services import attendance_service, class_service
from app.ui.fees.fees_page import fill_box, make_table


class AttendancePage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine, self.rows = engine, []
        layout = QVBoxLayout(self)
        self.title = QLabel("Student Attendance")
        self.title.setObjectName("title")
        layout.addWidget(self.title)
        self.form = form = QFormLayout()
        self.session_box, self.section_box, self.day = QComboBox(), QComboBox(), QDateEdit()
        self.day.setCalendarPopup(True)
        self.day.setDisplayFormat("dd-MM-yyyy")
        self.day.setDate(QDate.currentDate())
        self.day.setMaximumDate(QDate.currentDate())
        form.addRow("Session", self.session_box)
        form.addRow("Class - Section", self.section_box)
        form.addRow("Date", self.day)
        layout.addLayout(form)
        self.state = QLabel()
        layout.addWidget(self.state)
        self.table = make_table(["Student", "Status"])
        self.table.verticalHeader().setDefaultSectionSize(42)
        layout.addWidget(self.table)
        save = QPushButton("Save attendance")
        save.clicked.connect(self.save)
        layout.addWidget(save)
        self.session_box.currentIndexChanged.connect(self.show_sheet)
        self.section_box.currentIndexChanged.connect(self.show_sheet)
        self.day.dateChanged.connect(self.show_sheet)

    def showEvent(self, event):
        super().showEvent(event)
        self.day.setMaximumDate(QDate.currentDate())
        fill_box(self.session_box, class_service.sessions(self.engine))
        fill_box(self.section_box, class_service.sections(self.engine))
        self.show_sheet()

    def load_rows(self, day):
        return attendance_service.day_sheet(
            self.engine, self.session_box.currentData(), self.section_box.currentData(), day)

    def save_marks(self, day, marks):
        attendance_service.save_day(self.engine, day, marks)

    def show_sheet(self):
        self.rows = self.load_rows(self.day.date().toPython())
        saved = any(status for _, _, status in self.rows)
        self.state.setText(f"{len(self.rows)} records. "
                           + ("Already saved: changes will be recorded." if saved
                              else "Not saved yet."))
        self.table.setRowCount(len(self.rows))
        for r, (_, name, status) in enumerate(self.rows):
            self.table.setItem(r, 0, QTableWidgetItem(name))
            box = QComboBox()
            box.addItems(attendance_service.STATUSES)
            box.setCurrentText(status or "Present")
            self.table.setCellWidget(r, 1, box)

    def save(self):
        marks = {row[0]: self.table.cellWidget(r, 1).currentText()
                 for r, row in enumerate(self.rows)}
        try:
            self.save_marks(self.day.date().toPython(), marks)
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("Attendance save failed")
            QMessageBox.critical(self, "Error", "Could not save. See the log file.")
            return
        QMessageBox.information(self, "Saved", "Attendance saved.")
        self.show_sheet()