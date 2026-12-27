import logging
import uuid

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QVBoxLayout, QWidget)

from app.core.paths import get_paths
from app.services import class_service, payment_service, receipt_service, school_service
from app.ui.fees.fees_page import fill_box, fill_table, make_table, try_save
from app.utils.money import rupees


class PaymentsTab(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine, self.pending, self.paid = engine, [], []
        layout = QVBoxLayout(self)
        self.session_box, self.amount = QComboBox(), QLineEdit()
        self.amount.setPlaceholderText("Amount received (Rs)")
        self.due = make_table(["Student", "Month", "Total", "Balance"])
        self.due.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.history = make_table(["Receipt", "Student", "Date", "Paid"])
        button = QPushButton("Receive payment for selected invoice")
        button.clicked.connect(self.receive)
        for widget in (self.session_box, QLabel("Pending fees"), self.due, self.amount, button,
                       QLabel("Payments (double-click to open receipt)"), self.history):
            layout.addWidget(widget)
        self.session_box.currentIndexChanged.connect(self.show_rows)
        self.history.cellDoubleClicked.connect(
            lambda row, _: self.open_receipt(self.paid[row][0]))

    def showEvent(self, event):
        super().showEvent(event)
        fill_box(self.session_box, class_service.sessions(self.engine))
        self.show_rows()

    def show_rows(self):
        session_id = self.session_box.currentData()
        self.pending = payment_service.pending(self.engine, session_id)
        self.paid = payment_service.payments(self.engine, session_id)
        self.token = str(uuid.uuid4())
        fill_table(self.due, [(name, month, rupees(total), rupees(balance))
                              for _, name, month, total, balance in self.pending])
        fill_table(self.history, [(f"RCP-{i:05d}", name, day.strftime("%d-%m-%Y"), rupees(paid))
                                  for i, name, day, paid in self.paid])
        self.due.clearSelection()
        self.due.setCurrentCell(-1, -1)

    def receive(self):
        row = self.due.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Please check", "Select a pending invoice.")
            return
        invoice_id, name = self.pending[row][:2]
        amount = self.amount.text()
        question = f"Receive Rs {amount} from {name}?"
        if QMessageBox.question(self, "Confirm", question) != QMessageBox.StandardButton.Yes:
            return
        saved = []
        if try_save(self, lambda: saved.append(
                payment_service.pay(self.engine, invoice_id, amount, self.token))):
            self.amount.clear()
            self.show_rows()
            self.open_receipt(saved[0])

    def open_receipt(self, payment_id):
        try:
            path = receipt_service.fee_receipt(
                get_paths(), payment_service.receipt_data(self.engine, payment_id),
                school_service.get_school(self.engine))
        except Exception:
            logging.exception("Receipt failed")
            QMessageBox.warning(self, "Receipt", "Payment is saved, but the PDF failed.")
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.information(self, "Receipt", f"Saved to:\n{path}")