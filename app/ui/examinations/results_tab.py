import logging

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QFormLayout, QHBoxLayout, QHeaderView, QLineEdit,
                               QMessageBox, QPushButton, QVBoxLayout, QWidget)

from app.core.paths import get_paths
from app.services import (class_service, exam_service, export_service, result_service,
                          school_service)
from app.ui.fees.fees_page import fill_box, fill_table, make_table, try_save

REPORTS = {"Result sheet": result_service.result_sheet,
           "Subject performance": result_service.subject_performance}


class ResultsTab(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.exam_box, self.section_box, self.report = QComboBox(), QComboBox(), QComboBox()
        self.report.addItems(REPORTS)
        self.rules = QLineEdit()
        save = QPushButton("Save grade rules for this exam")
        save.clicked.connect(self.save_rules)
        for label, widget in (("Exam", self.exam_box), ("Class - Section", self.section_box),
                              ("Report", self.report), ("Grades", self.rules), ("", save)):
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
        self.exam_box.currentIndexChanged.connect(self.load_rules)

    def showEvent(self, event):
        super().showEvent(event)
        fill_box(self.exam_box, exam_service.exams(self.engine))
        fill_box(self.section_box, class_service.sections(self.engine))
        self.load_rules()

    def load_rules(self):
        self.rules.setText(result_service.get_rules(self.engine, self.exam_box.currentData()))

    def save_rules(self):
        if try_save(self, lambda: result_service.save_rules(
                self.engine, self.exam_box.currentData(), self.rules.text())):
            self.load_rules()
            QMessageBox.information(self, "Saved", "Grade rules saved.")

    def run(self, export):
        try:
            title, headers, rows = REPORTS[self.report.currentText()](
                self.engine, self.exam_box.currentData(), self.section_box.currentData())
            self.table.setColumnCount(len(headers))
            self.table.setHorizontalHeaderLabels(headers)
            self.table.horizontalHeader().setSectionResizeMode(
                QHeaderView.ResizeMode.ResizeToContents)
            fill_table(self.table, rows)
            if export:
                path = export(get_paths(), school_service.get_school(self.engine),
                              title, headers, rows)
                if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                    QMessageBox.information(self, "Saved", f"Saved to:\n{path}")
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
        except Exception:
            logging.exception("Result report failed")
            QMessageBox.critical(self, "Error", "Could not create the report. See the log file.")