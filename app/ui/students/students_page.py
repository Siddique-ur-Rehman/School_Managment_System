from PySide6.QtWidgets import QTabWidget

from app.ui.students.admission_page import AdmissionPage
from app.ui.students.list_page import StudentListPage


class StudentsPage(QTabWidget):
    def __init__(self, engine):
        super().__init__()
        self.addTab(StudentListPage(engine), "All Students")
        self.addTab(AdmissionPage(engine), "New Admission")