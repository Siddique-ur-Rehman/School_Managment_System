from PySide6.QtWidgets import QTabWidget

from app.ui.attendance.attendance_page import AttendancePage
from app.ui.attendance.reports_tab import AttendanceReportsTab
from app.ui.attendance.teacher_tab import TeacherTab


class AttendanceTabs(QTabWidget):
    def __init__(self, engine):
        super().__init__()
        self.addTab(AttendancePage(engine), "Students")
        self.addTab(TeacherTab(engine), "Teachers")
        self.addTab(AttendanceReportsTab(engine), "Reports")