import logging

from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QMessageBox, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from app.services import class_service as service


class ClassesPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        title = QLabel("Classes & Sections")
        title.setObjectName("title")
        layout.addWidget(title)

        self.session_name, self.class_name, self.section_name = QLineEdit(), QLineEdit(), QLineEdit()
        self.session_name.setPlaceholderText("Session, e.g. 2026-27")
        self.class_name.setPlaceholderText("Class, e.g. Class 1")
        self.section_name.setPlaceholderText("Section, e.g. A")
        self.class_box = QComboBox()
        self._row(layout, self.session_name, self._button("Add session", self.add_session))
        self._row(layout, self.class_name, self._button("Add class", self.add_class))
        self._row(layout, self.class_box, self.section_name,
                  self._button("Add section", self.add_section))

        self.session_box, self.section_box = QComboBox(), QComboBox()
        self.session_box.currentIndexChanged.connect(self.show_list)
        self.section_box.currentIndexChanged.connect(self.show_list)
        self._row(layout, QLabel("Session"), self.session_box, QLabel("Section"), self.section_box)
        self.student_box = QComboBox()
        self._row(layout, self.student_box, self._button("Put in this section", self.assign))

        self.strength = QLabel()
        layout.addWidget(self.strength)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Admission No", "Name", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)

    def _button(self, text, action):
        button = QPushButton(text)
        button.clicked.connect(action)
        return button

    def _row(self, layout, *widgets):
        row = QHBoxLayout()
        for widget in widgets:
            row.addWidget(widget, 0 if isinstance(widget, (QLabel, QPushButton)) else 1)
        layout.addLayout(row)

    def showEvent(self, event):
        super().showEvent(event)
        self.reload()

    def reload(self):
        for box, items in ((self.class_box, service.classes(self.engine)),
                           (self.session_box, service.sessions(self.engine)),
                           (self.section_box, service.sections(self.engine)),
                           (self.student_box, service.active_students(self.engine))):
            selected = box.currentData()
            box.blockSignals(True)
            box.clear()
            for item_id, text in items:
                box.addItem(text, item_id)
            box.setCurrentIndex(max(box.findData(selected), 0) if items else -1)
            box.blockSignals(False)
        self.show_list()

    def show_list(self):
        rows = service.class_list(self.engine, self.session_box.currentData(),
                                  self.section_box.currentData())
        self.strength.setText(f"Class strength: {len(rows)}")
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                self.table.setItem(r, c, QTableWidgetItem(value))

    def _run(self, action, box=None):
        try:
            action()
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("Classes action failed")
            QMessageBox.critical(self, "Error", "Could not save. See the log file.")
            return
        if box:
            box.clear()
        self.reload()

    def add_session(self):
        self._run(lambda: service.add_session(self.engine, self.session_name.text()),
                  self.session_name)

    def add_class(self):
        self._run(lambda: service.add_class(self.engine, self.class_name.text()), self.class_name)

    def add_section(self):
        self._run(lambda: service.add_section(
            self.engine, self.class_box.currentData(), self.section_name.text()), self.section_name)

    def assign(self):
        self._run(lambda: service.assign_student(
            self.engine, self.student_box.currentData(),
            self.session_box.currentData(), self.section_box.currentData()))