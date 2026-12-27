import logging

from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView,
                               QLineEdit, QMessageBox, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from app.services import student_query
from app.ui.students.profile_dialog import ProfileDialog

COLUMNS = {"Admission No": "admission_no", "Name": "name", "Guardian": "guardian_name",
           "Phone": "phone", "Status": "status"}


class StudentListPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine, self.rows = engine, []
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search name, admission no or guardian")
        self.status = QComboBox()
        self.status.addItem("All", None)
        for status in student_query.STATUSES:
            self.status.addItem(status.title(), status)
        self.search.textChanged.connect(self.refresh)
        self.status.currentIndexChanged.connect(self.refresh)
        top.addWidget(self.search)
        top.addWidget(self.status)
        layout.addLayout(top)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(list(COLUMNS))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.cellDoubleClicked.connect(self.open_profile)
        self.table.setToolTip("Double-click a student to open the profile")
        layout.addWidget(self.table)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        try:
            self.rows = student_query.search_students(
                self.engine, self.search.text(), self.status.currentData())
        except Exception:
            logging.exception("Student list failed")
            QMessageBox.critical(self, "Error", "Could not load students. See the log file.")
            return
        self.table.setRowCount(len(self.rows))
        for r, student in enumerate(self.rows):
            for c, key in enumerate(COLUMNS.values()):
                self.table.setItem(r, c, QTableWidgetItem(student[key] or "-"))

    def open_profile(self, row, _column):
        if ProfileDialog(self.engine, self.rows[row], self).exec():
            self.refresh()