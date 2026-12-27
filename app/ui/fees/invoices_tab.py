from PySide6.QtCore import QDate
from PySide6.QtWidgets import (QComboBox, QDateEdit, QFormLayout, QMessageBox, QPushButton,
                               QVBoxLayout, QWidget)

from app.services import class_service, invoice_service
from app.ui.fees.fees_page import fill_box, fill_table, make_table, try_save
from app.utils.money import rupees


class InvoicesTab(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.session_box, self.month, self.due = QComboBox(), QDateEdit(), QDateEdit()
        self.month.setDisplayFormat("MM-yyyy")
        self.month.setDate(QDate.currentDate())
        self.due.setDisplayFormat("dd-MM-yyyy")
        self.due.setCalendarPopup(True)
        self.due.setDate(QDate.currentDate().addDays(10))
        form.addRow("Session", self.session_box)
        form.addRow("Fee month", self.month)
        form.addRow("Due date", self.due)
        button = QPushButton("Generate monthly invoices")
        button.clicked.connect(self.generate)
        form.addRow(button)
        layout.addLayout(form)
        self.table = make_table(["Invoice", "Admission No", "Name", "Amount", "Due date"])
        layout.addWidget(self.table)
        self.session_box.currentIndexChanged.connect(self.show_rows)
        self.month.dateChanged.connect(self.show_rows)

    def showEvent(self, event):
        super().showEvent(event)
        fill_box(self.session_box, class_service.sessions(self.engine))
        self.show_rows()

    def period(self):
        return self.month.date().toString("yyyy-MM")

    def show_rows(self):
        rows = invoice_service.list_invoices(
            self.engine, self.session_box.currentData(), self.period())
        fill_table(self.table, [(f"INV-{i:05d}", number, name, rupees(total),
                                 due.strftime("%d-%m-%Y"))
                                for i, number, name, total, due in rows])

    def generate(self):
        def action():
            created, no_fee = invoice_service.generate_monthly(
                self.engine, self.session_box.currentData(), self.period(),
                self.due.date().toPython())
            missing = invoice_service.unassigned_count(self.engine, self.session_box.currentData())
            QMessageBox.information(self, "Invoices", (
                    f"{created} invoices created.\n"
                    f"{no_fee} students: their class has no monthly fee.\n"
                    f"{missing} students are not in any class for this session "
                    "(see Classes & Sections)."))
        if try_save(self, action):
            self.show_rows()