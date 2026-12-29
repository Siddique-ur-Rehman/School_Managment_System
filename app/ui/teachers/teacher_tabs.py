from PySide6.QtWidgets import QTabWidget

from app.ui.teachers.salary_tab import SalaryTab
from app.ui.teachers.teachers_page import TeachersPage


class TeacherTabs(QTabWidget):
    def __init__(self, engine):
        super().__init__()
        self.addTab(TeachersPage(engine), "Teachers")
        self.addTab(SalaryTab(engine), "Salaries")