import logging

from PySide6.QtCore import QDate, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QDateEdit, QFormLayout, QHBoxLayout, QMessageBox,
                               QPushButton, QVBoxLayout, QWidget)

from app.core.paths import get_paths
from app.services import export_service, fee_report_service as reports, school_service
from app.ui.fees.fees_page import fill_box, fill_table, make_table
from app.utils.money import rupees


class ReportsTab(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.report, self.day, self.student = QComboBox(), QDateEdit(), QComboBox()
        self.report.addItems(reports.REPORTS)
        self.day.setCalendarPopup(True)
        self.day.setDisplayFormat("dd-MM-yyyy")
        self.day.setDate(QDate.currentDate())
        form.addRow("Report", self.report)
        form.addRow("Date / month", self.day)
        form.addRow("Student (history only)", self.student)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        for text, export in (("Show", None), ("Export PDF", export_service.to_pdf),
                             ("Export Excel", export_service.to_excel)):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, e=export: self.run(e))
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.table = make_table([])
        layout.addWidget(self.table)

    def showEvent(self, event):
        super().showEvent(event)
        fill_box(self.student, reports.all_students(self.engine))

    def run(self, export):
        try:
            title, headers, rows = reports.build(
                self.engine, self.report.currentText(), self.day.date().toPython(),
                self.student.currentData())
            self.table.setColumnCount(len(headers))
            self.table.setHorizontalHeaderLabels(list(headers))
            fill_table(self.table, [[rupees(v) if isinstance(v, reports.Money) else v
                                     for v in row] for row in rows])
            if export:
                path = export(get_paths(), school_service.get_school(self.engine),
                              title, headers, rows)
                if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                    QMessageBox.information(self, "Saved", f"Saved to:\n{path}")
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
        except Exception:
            logging.exception("Report failed")
            QMessageBox.critical(self, "Error", "Could not create the report. See the log file.")