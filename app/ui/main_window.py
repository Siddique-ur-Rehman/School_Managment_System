from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QHBoxLayout, QListWidget, QMainWindow,
                               QMessageBox, QPushButton, QStackedWidget,
                               QVBoxLayout, QWidget)
from app.ui.attendance.attendance_page import AttendancePage
from app.ui.classes.academics_page import AcademicsPage
from app.ui.dashboard_page import DashboardPage
from app.ui.examinations.exams_page import ExamsPage
from app.ui.examinations.results_tab import ResultsTab
from app.ui.reports.reports_page import ReportsPage
from app.ui.monthly_records.monthly_page import MonthlyPage
from app.ui.datesheets.datesheet_page import DateSheetPage
from app.ui.fees.charges_tab import ChargesTab
from app.ui.attendance.attendance_tabs import AttendanceTabs
from app.ui.timetable.timetable_page import TimetablePage

from app.ui.fees.fees_page import FeesPage
from app.ui.fees.invoices_tab import InvoicesTab
from app.ui.fees.payments_tab import PaymentsTab
from app.ui.fees.reports_tab import ReportsTab
from app.ui.results.dmc_page import DmcPage
from app.ui.settings_tabs import SettingsTabs
from app.ui.students.students_page import StudentsPage
from app.ui.teachers.teachers_page import TeachersPage

MODULES = ["Dashboard", "Student Management", "Classes & Sections", "Teacher Management",
           "Fee Management", "Attendance", "Examination Management", "Date Sheets","Timetable",
           "DMC / Result Cards", "Monthly Student Records", "Reports & Printing",
           "Settings & Backup"]


class MainWindow(QMainWindow):
    def __init__(self, engine):
        super().__init__()
        self.logged_out = False
        self.setWindowTitle("School Management System")
        self.resize(1100, 700)

        
        # Add a module here when it is built; the others stay greyed out.
        pages = {"Dashboard": DashboardPage(engine),
                 "Student Management": StudentsPage(engine),
                 "Settings & Backup": SettingsTabs(engine),
                 "Classes & Sections": AcademicsPage(engine),
                 "Teacher Management": TeachersPage(engine),
                 "Fee Management": FeesPage(engine),
                 "Attendance": AttendancePage(engine),
                 "Attendance": AttendanceTabs(engine),
                 "Examination Management": ExamsPage(engine),
                 "Date Sheets": DateSheetPage(engine),
                 "DMC / Result Cards": DmcPage(engine),
                 "Monthly Student Records": MonthlyPage(engine),
                 "Timetable": TimetablePage(engine),
                 "Reports & Printing": ReportsPage(engine)}
        
        pages["Fee Management"].addTab(InvoicesTab(engine), "Invoices")
        pages["Fee Management"].addTab(PaymentsTab(engine), "Payments")
        pages["Fee Management"].addTab(ChargesTab(engine), "Charges & Fines")
        pages["Fee Management"].addTab(ReportsTab(engine), "Reports")

        self.stack = QStackedWidget()
        pages["Examination Management"].addTab(ResultsTab(engine), "Results")
        self.sidebar = QListWidget()
        self.sidebar.setObjectName("sidebar")
        for name in MODULES:
            self.sidebar.addItem(name)
            item = self.sidebar.item(self.sidebar.count() - 1)
            if name in pages:
                item.setData(Qt.ItemDataRole.UserRole, self.stack.addWidget(pages[name]))
            else:
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                item.setToolTip("Coming in a later update")
        self.sidebar.currentItemChanged.connect(self.show_page)
        self.sidebar.setCurrentRow(0)

        logout = QPushButton("Logout")
        logout.clicked.connect(self.logout)
        left = QVBoxLayout()
        left.addWidget(self.sidebar)
        left.addWidget(logout)
        panel = QWidget()
        panel.setLayout(left)
        panel.setFixedWidth(250)

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.addWidget(panel)
        layout.addWidget(self.stack)
        self.setCentralWidget(central)

    def show_page(self, item, _previous=None):
        if item is not None:
            self.stack.setCurrentIndex(item.data(Qt.ItemDataRole.UserRole))

    def logout(self):
        if QMessageBox.question(self, "Logout", "Do you want to logout?") == QMessageBox.StandardButton.Yes:
            self.logged_out = True
            self.close()
    