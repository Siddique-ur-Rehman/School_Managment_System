from PySide6.QtCore import QDate
from PySide6.QtWidgets import (QComboBox, QDateEdit, QFormLayout, QLineEdit, QMessageBox,
                               QPushButton, QWidget)

from app.services import charge_service, class_service
from app.ui.fees.fees_page import fill_box, try_save


class ChargesTab(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        form = QFormLayout(self)
        self.session_box, self.charge_box = QComboBox(), QComboBox()
        self.due, self.fine = QDateEdit(), QLineEdit()
        self.due.setCalendarPopup(True)
        self.due.setDisplayFormat("dd-MM-yyyy")
        self.due.setDate(QDate.currentDate().addDays(10))
        form.addRow("Session", self.session_box)
        form.addRow("Student and fee", self.charge_box)
        form.addRow("Due date", self.due)
        add, fine = QPushButton("Add charge"), QPushButton("Apply late fine to overdue invoices")
        add.clicked.connect(self.add_charge)
        fine.clicked.connect(self.apply_fine)
        form.addRow(add)
        form.addRow("Late fine (Rs)", self.fine)
        form.addRow(fine)
        self.session_box.currentIndexChanged.connect(self.load_charges)

    def showEvent(self, event):
        super().showEvent(event)
        fill_box(self.session_box, class_service.sessions(self.engine))
        self.load_charges()

    def load_charges(self):
        self.charge_box.clear()
        for key, label in charge_service.one_off_fees(self.engine, self.session_box.currentData()):
            self.charge_box.addItem(label, key)

    def add_charge(self):
        key = self.charge_box.currentData()
        if not key:
            QMessageBox.warning(self, "Please check",
                                "Add an 'admission' or 'other' fee for the class first.")
            return
        if try_save(self, lambda: charge_service.charge(
                self.engine, *key, self.due.date().toPython())):
            QMessageBox.information(self, "Saved", "Charge added. Collect it under Payments.")

    def apply_fine(self):
        question = "Add this fine to every overdue unpaid invoice?"
        if QMessageBox.question(self, "Confirm", question) != QMessageBox.StandardButton.Yes:
            return
        done = []
        if try_save(self, lambda: done.append(charge_service.apply_late_fine(
                self.engine, self.session_box.currentData(), self.fine.text()))):
            QMessageBox.information(self, "Late fine", f"{done[0]} invoices fined.")