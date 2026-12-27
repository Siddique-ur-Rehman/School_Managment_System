import logging

from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFormLayout, QHeaderView, QLineEdit,
                               QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from app.services import class_service, subject_service


class SubjectsPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.class_box, self.subject_name = QComboBox(), QLineEdit()
        self.session_box, self.section_box = QComboBox(), QComboBox()
        self.subject_box, self.teacher_box = QComboBox(), QComboBox()
        add, assign = QPushButton("Add subject to class"), QPushButton("Assign teacher")
        add.clicked.connect(self.add_subject)
        assign.clicked.connect(self.assign)
        form.addRow("Class", self.class_box)
        form.addRow("New subject", self.subject_name)
        form.addRow(add)
        form.addRow("Session", self.session_box)
        form.addRow("Section", self.section_box)
        form.addRow("Subject", self.subject_box)
        form.addRow("Teacher", self.teacher_box)
        form.addRow(assign)
        layout.addLayout(form)

        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Subject", "Teacher"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)
        self.session_box.currentIndexChanged.connect(self.show_assignments)
        self.section_box.currentIndexChanged.connect(self.show_assignments)

    def showEvent(self, event):
        super().showEvent(event)
        self.reload()

    def _fill(self, box, items):
        selected = box.currentData()
        box.blockSignals(True)
        box.clear()
        for item_id, text in items:
            box.addItem(text, item_id)
        box.setCurrentIndex(max(box.findData(selected), 0) if items else -1)
        box.blockSignals(False)

    def reload(self):
        self._fill(self.class_box, class_service.classes(self.engine))
        self._fill(self.session_box, class_service.sessions(self.engine))
        self._fill(self.section_box, class_service.sections(self.engine))
        self._fill(self.teacher_box, subject_service.active_teachers(self.engine))
        self.show_assignments()

    def show_assignments(self):
        rows = subject_service.section_assignments(
            self.engine, self.session_box.currentData(), self.section_box.currentData())
        self._fill(self.subject_box, [(subject_id, name) for subject_id, name, _ in rows])
        self.table.setRowCount(len(rows))
        for r, (_, name, teacher) in enumerate(rows):
            self.table.setItem(r, 0, QTableWidgetItem(name))
            self.table.setItem(r, 1, QTableWidgetItem(teacher))

    def _run(self, action):
        try:
            action()
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return False
        except Exception:
            logging.exception("Subject action failed")
            QMessageBox.critical(self, "Error", "Could not save. See the log file.")
            return False
        self.reload()
        return True

    def add_subject(self):
        if self._run(lambda: subject_service.add_subject_to_class(
                self.engine, self.class_box.currentData(), self.subject_name.text())):
            self.subject_name.clear()

    def assign(self):
        self._run(lambda: subject_service.assign_teacher(
            self.engine, self.session_box.currentData(), self.section_box.currentData(),
            self.subject_box.currentData(), self.teacher_box.currentData()))