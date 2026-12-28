import logging

from PySide6.QtCore import QDate, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QDateEdit, QFormLayout, QHBoxLayout, QHeaderView,
                               QMessageBox, QPushButton, QVBoxLayout, QWidget)

from app.core.paths import get_paths
from app.services import (attendance_report_service as reports, class_service, export_service,
                          fee_report_service, school_service)
from app.ui.fees.fees_page import fill_box, fill_table, make_table


class AttendanceReportsTab(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.report, self.month = QComboBox(), QDateEdit()
        self.session_box, self.section_box, self.student = QComboBox(), QComboBox(), QComboBox()
        self.report.addItems(reports.REPORTS)
        self.month.setDisplayFormat("MM-yyyy")
        self.month.setDate(QDate.currentDate())
        for label, box in (("Report", self.report), ("Month", self.month),
                           ("Session", self.session_box), ("Class - Section", self.section_box),
                           ("Student (history only)", self.student)):
            form.addRow(label, box)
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
        fill_box(self.student, fee_report_service.all_students(self.engine))

    def run(self, export):
        try:
            title, headers, rows = reports.build(
                self.engine, self.report.currentText(), self.month.date().toPython(),
                self.session_box.currentData(), self.section_box.currentData(),
                self.student.currentData())
            self.table.setColumnCount(len(headers))
            self.table.setHorizontalHeaderLabels(headers)
            self.table.horizontalHeader().setSectionResizeMode(
                QHeaderView.ResizeMode.ResizeToContents)
            fill_table(self.table, [[str(v) for v in row] for row in rows])
            if export:
                path = export(get_paths(), school_service.get_school(self.engine),
                              title, headers, rows)
                if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                    QMessageBox.information(self, "Saved", f"Saved to:\n{path}")
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
        except Exception:
            logging.exception("Attendance report failed")
            QMessageBox.critical(self, "Error", "Could not create the report. See the log file.")