from PySide6.QtWidgets import QTabWidget

from app.ui.classes.classes_page import ClassesPage
from app.ui.classes.promotion_page import PromotionPage
from app.ui.classes.subjects_page import SubjectsPage


class AcademicsPage(QTabWidget):
    def __init__(self, engine):
        super().__init__()
        self.addTab(ClassesPage(engine), "Classes & Students")
        self.addTab(SubjectsPage(engine), "Subjects & Teachers")
        self.addTab(PromotionPage(engine), "Promotion")