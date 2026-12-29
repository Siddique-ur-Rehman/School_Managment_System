import logging

from PySide6.QtCore import QTime, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QFormLayout, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QTimeEdit, QVBoxLayout, QWidget)

from app.core.paths import get_paths
from app.services import (class_service, export_service, school_service, subject_service,
                          timetable_service as service)
from app.ui.fees.fees_page import fill_box, fill_table, make_table, try_save


class TimetablePage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine, self.ids = engine, []
        layout = QVBoxLayout(self)
        title = QLabel("Timetable")
        title.setObjectName("title")
        layout.addWidget(title)
        form = QFormLayout()
        self.session_box, self.section_box = QComboBox(), QComboBox()
        self.view_box, self.day_box = QComboBox(), QComboBox()
        self.subject_box, self.teacher_box = QComboBox(), QComboBox()
        self.start, self.end = QTimeEdit(QTime(8, 0)), QTimeEdit(QTime(8, 40))
        self.day_box.addItem("All days (Mon-Sat)", list(range(6)))
        for number, name in enumerate(service.DAYS):
            self.day_box.addItem(name, [number])
        for label, widget in (("Session", self.session_box), ("Class - Section", self.section_box),
                              ("Day", self.day_box), ("Start", self.start), ("End", self.end),
                              ("Subject", self.subject_box), ("Teacher", self.teacher_box),
                              ("Show timetable of", self.view_box)):
            form.addRow(label, widget)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        for text, action in (("Add period", self.add), ("Remove selected", self.remove),
                             ("Export PDF", lambda: self.export(export_service.to_pdf)),
                             ("Export Excel", lambda: self.export(export_service.to_excel))):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, a=action: a())
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.table = make_table(["Time", *service.DAYS])
        layout.addWidget(self.table)
        self.session_box.currentIndexChanged.connect(self.load_subjects)
        self.section_box.currentIndexChanged.connect(self.load_subjects)
        self.view_box.currentIndexChanged.connect(self.show_grid)

    def showEvent(self, event):
        super().showEvent(event)
        teachers = subject_service.active_teachers(self.engine)
        fill_box(self.session_box, class_service.sessions(self.engine))
        fill_box(self.section_box, class_service.sections(self.engine))
        fill_box(self.teacher_box,
                 [(service.ASSIGNED, "Assigned teacher of this subject")] + teachers)
        fill_box(self.view_box, [(0, "Selected class")] + teachers)
        self.load_subjects()

    def load_subjects(self):
        rows = subject_service.section_assignments(
            self.engine, self.session_box.currentData(), self.section_box.currentData())
        fill_box(self.subject_box, [(i, name) for i, name, _ in rows if i is not None])
        self.show_grid()

    def data(self):
        teacher = self.view_box.currentData()
        return service.grid(self.engine, self.session_box.currentData(),
                            None if teacher else self.section_box.currentData(), teacher or None)

    def show_grid(self):
        try:
            _, _, rows, self.ids = self.data()
        except ValueError:
            rows, self.ids = [], []
        fill_table(self.table, rows)
        self.table.resizeRowsToContents()
        self.table.setCurrentCell(-1, -1)

    def add(self):
        if try_save(self, lambda: service.add_period(
                self.engine, self.session_box.currentData(), self.section_box.currentData(),
                self.day_box.currentData(), self.start.time().toPython(),
                self.end.time().toPython(), self.subject_box.currentData(),
                self.teacher_box.currentData())):
            self.show_grid()

    def remove(self):
        row, column = self.table.currentRow(), self.table.currentColumn()
        entry = self.ids[row][column] if row >= 0 and column >= 0 else None
        if entry is None:
            QMessageBox.warning(self, "Please check", "Click a period in the table first.")
            return
        question = "Remove this period?"
        if (QMessageBox.question(self, "Confirm", question) == QMessageBox.StandardButton.Yes
                and try_save(self, lambda: service.remove_period(self.engine, entry))):
            self.show_grid()

    def export(self, writer):
        try:
            title, headers, rows, _ = self.data()
            path = writer(get_paths(), school_service.get_school(self.engine),
                          title, headers, rows)
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("Timetable export failed")
            QMessageBox.critical(self, "Error", "Could not create the file. See the log file.")
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.information(self, "Saved", f"Saved to:\n{path}")