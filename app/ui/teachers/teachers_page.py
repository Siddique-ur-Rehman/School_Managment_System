import logging

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDateEdit, QFormLayout, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton,
                               QTableWidget, QTableWidgetItem, QWidget)

from app.services import teacher_service

TEXT_FIELDS = (("name", "Name *"), ("phone", "Phone"), ("address", "Address"),
               ("qualification", "Qualification"), ("salary", "Monthly salary (Rs)"))


class TeachersPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine, self.rows, self.teacher_id = engine, [], None
        layout = QHBoxLayout(self)

        form = QFormLayout()
        self.title = QLabel()
        self.title.setObjectName("title")
        form.addRow(self.title)
        self.fields = {key: QLineEdit() for key, _ in TEXT_FIELDS}
        for key, label in TEXT_FIELDS:
            form.addRow(label, self.fields[key])
        self.joining = QDateEdit()
        self.joining.setCalendarPopup(True)
        self.joining.setDisplayFormat("dd-MM-yyyy")
        self.status = QComboBox()
        self.status.addItems(["active", "left"])
        form.addRow("Joining date", self.joining)
        form.addRow("Status", self.status)
        for text, action in (("Save", self.save), ("New teacher", self.clear)):
            button = QPushButton(text)
            button.clicked.connect(action)
            form.addRow(button)
        layout.addLayout(form, 2)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["ID", "Name", "Phone", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.cellClicked.connect(self.load)
        layout.addWidget(self.table, 3)
        self.clear()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        self.rows = teacher_service.list_teachers(self.engine)
        self.table.setRowCount(len(self.rows))
        for r, teacher in enumerate(self.rows):
            for c, key in enumerate(("teacher_no", "name", "phone", "status")):
                self.table.setItem(r, c, QTableWidgetItem(teacher[key] or "-"))

    def clear(self):
        self.teacher_id = None
        self.title.setText("New Teacher")
        for box in self.fields.values():
            box.clear()
        self.joining.setDate(QDate.currentDate())
        self.status.setCurrentText("active")
        self.table.clearSelection()

    def load(self, row, _column):
        teacher = self.rows[row]
        self.teacher_id = teacher["id"]
        self.title.setText(f"Edit {teacher['teacher_no']}")
        for key in ("name", "phone", "address", "qualification"):
            self.fields[key].setText(teacher[key] or "")
        rupees, paisa = divmod(teacher["salary_paisa"], 100)
        self.fields["salary"].setText(f"{rupees}.{paisa:02d}")
        day = teacher["joining_date"]
        self.joining.setDate(QDate(day.year, day.month, day.day))
        self.status.setCurrentText(teacher["status"])

    def save(self):
        data = {key: box.text() for key, box in self.fields.items()}
        data.update(joining_date=self.joining.date().toPython(), status=self.status.currentText())
        try:
            number = teacher_service.save_teacher(self.engine, data, self.teacher_id)
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("Teacher save failed")
            QMessageBox.critical(self, "Error", "Could not save. See the log file.")
            return
        QMessageBox.information(self, "Saved", f"Teacher saved: {number}")
        self.clear()
        self.refresh()