from PySide6.QtWidgets import (QComboBox, QFormLayout, QLineEdit, QMessageBox, QPushButton,
                               QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from app.services import class_service, exam_service as service
from app.ui.fees.fees_page import fill_box, make_table, try_save


class ExamSetupTab(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        form = QFormLayout(self)
        self.session_box, self.type_box, self.name = QComboBox(), QComboBox(), QLineEdit()
        self.type_box.addItems(service.EXAM_TYPES)
        self.exam_box, self.class_box, self.subject_box = QComboBox(), QComboBox(), QComboBox()
        self.total, self.passing = QLineEdit("100"), QLineEdit("33")
        create, add = QPushButton("Create exam"), QPushButton("Save subject marks")
        create.clicked.connect(self.create)
        add.clicked.connect(self.add_subject)
        for label, widget in (("Session", self.session_box), ("Type", self.type_box),
                              ("Exam name", self.name), ("", create), ("Exam", self.exam_box),
                              ("Class", self.class_box), ("Subject", self.subject_box),
                              ("Total marks", self.total), ("Passing marks", self.passing),
                              ("", add)):
            form.addRow(label, widget)
        self.class_box.currentIndexChanged.connect(self.load_subjects)

    def showEvent(self, event):
        super().showEvent(event)
        fill_box(self.session_box, class_service.sessions(self.engine))
        fill_box(self.exam_box, service.exams(self.engine))
        fill_box(self.class_box, class_service.classes(self.engine))
        self.load_subjects()

    def load_subjects(self):
        fill_box(self.subject_box,
                 service.class_subjects(self.engine, self.class_box.currentData()))

    def create(self):
        if try_save(self, lambda: service.create_exam(
                self.engine, self.session_box.currentData(), self.name.text(),
                self.type_box.currentText())):
            self.name.clear()
            fill_box(self.exam_box, service.exams(self.engine))
            QMessageBox.information(self, "Saved", "Exam created.")

    def add_subject(self):
        if try_save(self, lambda: service.set_exam_subject(
                self.engine, self.exam_box.currentData(), self.subject_box.currentData(),
                self.total.text(), self.passing.text())):
            QMessageBox.information(self, "Saved", "Subject added to the exam.")


class MarksTab(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine, self.rows = engine, []
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.exam_box, self.section_box, self.paper_box = QComboBox(), QComboBox(), QComboBox()
        form.addRow("Exam", self.exam_box)
        form.addRow("Class - Section", self.section_box)
        form.addRow("Subject", self.paper_box)
        layout.addLayout(form)
        self.table = make_table(["Student", "Marks (A = absent)"])
        self.table.verticalHeader().setDefaultSectionSize(40)
        layout.addWidget(self.table)
        save = QPushButton("Save marks")
        save.clicked.connect(self.save)
        layout.addWidget(save)
        self.exam_box.currentIndexChanged.connect(self.load_papers)
        self.section_box.currentIndexChanged.connect(self.load_papers)
        self.paper_box.currentIndexChanged.connect(self.show_sheet)

    def showEvent(self, event):
        super().showEvent(event)
        fill_box(self.exam_box, service.exams(self.engine))
        fill_box(self.section_box, class_service.sections(self.engine))
        self.load_papers()

    def load_papers(self):
        fill_box(self.paper_box, service.paper_choices(
            self.engine, self.exam_box.currentData(), self.section_box.currentData()))
        self.show_sheet()

    def show_sheet(self):
        self.rows = service.mark_sheet(
            self.engine, self.paper_box.currentData(), self.section_box.currentData())
        self.table.setRowCount(len(self.rows))
        for r, (_, name, entered) in enumerate(self.rows):
            self.table.setItem(r, 0, QTableWidgetItem(name))
            self.table.setCellWidget(r, 1, QLineEdit(entered))

    def save(self):
        entries = {row[0]: self.table.cellWidget(r, 1).text() for r, row in enumerate(self.rows)}
        if try_save(self, lambda: service.save_marks(
                self.engine, self.paper_box.currentData(), entries)):
            QMessageBox.information(self, "Saved", "Marks saved.")
            self.show_sheet()


class ExamsPage(QTabWidget):
    def __init__(self, engine):
        super().__init__()
        self.addTab(ExamSetupTab(engine), "Exams")
        self.addTab(MarksTab(engine), "Marks Entry")