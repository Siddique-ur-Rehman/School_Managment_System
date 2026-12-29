from datetime import date

from PySide6.QtWidgets import QDialog, QTabWidget, QVBoxLayout

from app.services import attendance_report_service, fee_report_service
from app.services.fee_report_service import Money
from app.ui.fees.fees_page import fill_table, make_table
from app.utils.money import rupees


class HistoryDialog(QDialog):
    def __init__(self, engine, student_id, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Fee and Attendance History")
        self.resize(650, 450)
        tabs = QTabWidget()
        QVBoxLayout(self).addWidget(tabs)
        fees = fee_report_service.build(
            engine, "Student fee history", date.today(), student_id)
        attendance = attendance_report_service.build(
            engine, "Student history", date.today(), student_id=student_id)
        for name, (title, headers, rows) in (("Fees", fees), ("Attendance", attendance)):
            table = make_table(list(headers))
            fill_table(table, [[rupees(v) if isinstance(v, Money) else v for v in row]
                               for row in rows])
            tabs.addTab(table, name)
        tabs.setTabToolTip(1, attendance[0])