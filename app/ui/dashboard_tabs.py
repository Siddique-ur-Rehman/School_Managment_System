from PySide6.QtWidgets import QTabWidget

from app.ui.dashboard_finance import DashboardFinance
from app.ui.dashboard_page import DashboardPage


class DashboardTabs(QTabWidget):
    def __init__(self, engine):
        super().__init__()
        self.addTab(DashboardPage(engine), "Overview")
        self.addTab(DashboardFinance(engine), "Fees & Exams")