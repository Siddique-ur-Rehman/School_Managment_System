import logging

from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFormLayout, QHeaderView, QLineEdit,
                               QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
                               QTabWidget, QVBoxLayout, QWidget)

from app.services import class_service, fee_setup_service
from app.utils.money import rupees


def make_table(headers) -> QTableWidget:
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.verticalHeader().setVisible(False)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    return table


def fill_table(table, rows):
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            table.setItem(r, c, QTableWidgetItem(value))


def fill_box(box, items):
    selected = box.currentData()
    box.blockSignals(True)
    box.clear()
    for item_id, text in items:
        box.addItem(text, item_id)
    box.setCurrentIndex(max(box.findData(selected), 0) if items else -1)
    box.blockSignals(False)


def try_save(parent, action) -> bool:
    try:
        action()
        return True
    except ValueError as error:
        QMessageBox.warning(parent, "Please check", str(error))
    except Exception:
        logging.exception("Fee action failed")
        QMessageBox.critical(parent, "Error", "Could not save. See the log file.")
    return False


class FeeSetupTab(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.session_box, self.class_box, self.type_box = QComboBox(), QComboBox(), QComboBox()
        self.type_box.addItems(fee_setup_service.FEE_TYPES)
        self.name, self.amount = QLineEdit(), QLineEdit()
        self.name.setPlaceholderText("e.g. Tuition")
        for label, widget in (("Session", self.session_box), ("Class", self.class_box),
                              ("Type", self.type_box), ("Fee name", self.name),
                              ("Amount (Rs)", self.amount)):
            form.addRow(label, widget)
        button = QPushButton("Save fee")
        button.clicked.connect(self.save)
        form.addRow(button)
        layout.addLayout(form)
        self.table = make_table(["Fee name", "Type", "Amount"])
        layout.addWidget(self.table)
        self.session_box.currentIndexChanged.connect(self.show_fees)
        self.class_box.currentIndexChanged.connect(self.show_fees)

    def showEvent(self, event):
        super().showEvent(event)
        fill_box(self.session_box, class_service.sessions(self.engine))
        fill_box(self.class_box, class_service.classes(self.engine))
        self.show_fees()

    def show_fees(self):
        rows = fee_setup_service.list_fees(
            self.engine, self.session_box.currentData(), self.class_box.currentData())
        fill_table(self.table, [(name, kind, rupees(paisa)) for name, kind, paisa in rows])

    def save(self):
        if try_save(self, lambda: fee_setup_service.save_fee(
                self.engine, self.session_box.currentData(), self.class_box.currentData(),
                self.type_box.currentText(), self.name.text(), self.amount.text())):
            self.name.clear()
            self.amount.clear()
            self.show_fees()


class ConcessionTab(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.student_box, self.amount, self.reason = QComboBox(), QLineEdit(), QLineEdit()
        form.addRow("Student", self.student_box)
        form.addRow("Admission Fee discount (Rs, 0 removes)", self.amount)
        form.addRow("Reason", self.reason)
        button = QPushButton("Save concession")
        button.clicked.connect(self.save)
        form.addRow(button)
        layout.addLayout(form)
        self.table = make_table(["Student", "Discount", "Reason"])
        layout.addWidget(self.table)

    def showEvent(self, event):
        super().showEvent(event)
        fill_box(self.student_box, class_service.active_students(self.engine))
        self.show_rows()

    def show_rows(self):
        rows = fee_setup_service.list_concessions(self.engine)
        fill_table(self.table, [(name, rupees(paisa), why) for name, paisa, why in rows])

    def save(self):
        if try_save(self, lambda: fee_setup_service.set_concession(
                self.engine, self.student_box.currentData(), self.amount.text(),
                self.reason.text())):
            self.amount.clear()
            self.reason.clear()
            self.show_rows()


class FeesPage(QTabWidget):
    def __init__(self, engine):
        super().__init__()
        self.addTab(FeeSetupTab(engine), "Class Fees")
        self.addTab(ConcessionTab(engine), "Concessions")