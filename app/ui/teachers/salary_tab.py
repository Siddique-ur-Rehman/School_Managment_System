import logging

from PySide6.QtCore import QDate, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QAbstractItemView, QDateEdit, QFormLayout, QInputDialog,
                               QMessageBox, QPushButton, QVBoxLayout, QWidget)

from app.core.paths import get_paths
from app.services import export_service, salary_service as service, school_service
from app.services.fee_report_service import Money
from app.ui.fees.fees_page import fill_table, make_table, try_save
from app.utils.money import rupees


class SalaryTab(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine, self.rows, self.keys = engine, [], []
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.month = QDateEdit(QDate.currentDate())
        self.month.setDisplayFormat("MM-yyyy")
        form.addRow("Salary month", self.month)
        layout.addLayout(form)
        self.table = make_table(service.HEADERS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        layout.addWidget(self.table)
        for text, action in (("Issue salary to selected teacher", self.pay),
                             ("Cancel selected payment", self.cancel),
                             ("Export PDF", lambda: self.export(export_service.to_pdf)),
                             ("Export Excel", lambda: self.export(export_service.to_excel))):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, a=action: a())
            layout.addWidget(button)
        self.month.dateChanged.connect(self.refresh)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def period(self):
        return self.month.date().toString("yyyy-MM")

    def refresh(self):
        self.rows, self.keys = service.month_sheet(self.engine, self.period())
        fill_table(self.table, [[rupees(v) if isinstance(v, Money) else v for v in row]
                                for row in self.rows])
        self.table.setCurrentCell(-1, -1)

    def selected(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Please check", "Select a teacher.")
        return row

    def pay(self):
        row = self.selected()
        if row < 0:
            return
        salary = self.rows[row][2]
        amount, ok = QInputDialog.getText(
            self, "Issue salary", f"Amount (Rs) for {self.rows[row][1]}, {self.period()}:",
            text=f"{salary // 100}.{salary % 100:02d}")
        if ok and try_save(self, lambda: service.pay_salary(
                self.engine, self.keys[row][0], self.period(), amount)):
            self.refresh()

    def cancel(self):
        row = self.selected()
        if row < 0:
            return
        payment_id = self.keys[row][1]
        if payment_id is None:
            QMessageBox.warning(self, "Please check", "No salary is issued for this month.")
            return
        reason, ok = QInputDialog.getText(self, "Cancel payment", "Reason:")
        if ok and try_save(self, lambda: service.cancel_salary(self.engine, payment_id, reason)):
            self.refresh()

    def export(self, writer):
        try:
            path = writer(get_paths(), school_service.get_school(self.engine),
                          f"Teacher Salaries - {self.period()}", service.HEADERS, self.rows)
        except Exception:
            logging.exception("Salary export failed")
            QMessageBox.critical(self, "Error", "Could not create the file. See the log file.")
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.information(self, "Saved", f"Saved to:\n{path}")