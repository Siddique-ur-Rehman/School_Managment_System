import logging

from PySide6.QtCore import QDate, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QDateEdit, QFormLayout, QHBoxLayout, QLabel,
                               QMessageBox, QPushButton, QVBoxLayout, QWidget)

from app.core.paths import get_paths
from app.services import (class_service, export_service, school_report_service as reports,
                          school_service)
from app.services.fee_report_service import Money
from app.ui.fees.fees_page import fill_box, fill_table, make_table
from app.utils.money import rupees


class ReportsPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        title = QLabel("Reports & Printing")
        title.setObjectName("title")
        hint = QLabel("Fee, attendance, result, DMC, date sheet, timetable and monthly reports "
                      "are inside their own modules.")
        hint.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(hint)
        form = QFormLayout()
        self.report, self.session_box, self.section_box = QComboBox(), QComboBox(), QComboBox()
        self.report.addItems(reports.REPORTS)
        today = QDate.currentDate()
        self.start, self.end = QDateEdit(QDate(today.year(), 1, 1)), QDateEdit(today)
        for box in (self.start, self.end):
            box.setCalendarPopup(True)
            box.setDisplayFormat("dd-MM-yyyy")
        for label, widget in (("Report", self.report), ("From (or attendance date)", self.start),
                              ("To", self.end), ("Session", self.session_box),
                              ("Class - Section", self.section_box)):
            form.addRow(label, widget)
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
        fill_box(self.session_box, class_service.sessions(self.engine))
        fill_box(self.section_box, class_service.sections(self.engine))

    def run(self, export):
        try:
            title, headers, rows = reports.build(
                self.engine, self.report.currentText(), self.start.date().toPython(),
                self.end.date().toPython(), self.session_box.currentData(),
                self.section_box.currentData())
            self.table.setColumnCount(len(headers))
            self.table.setHorizontalHeaderLabels(headers)
            fill_table(self.table, [[rupees(v) if isinstance(v, Money) else v for v in row]
                                    for row in rows])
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