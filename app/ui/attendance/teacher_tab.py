from app.services import teacher_attendance_service as service
from app.ui.attendance.attendance_page import AttendancePage


class TeacherTab(AttendancePage):
    """Same screen as students, without the session and class choices."""

    def __init__(self, engine):
        super().__init__(engine)
        for box in (self.session_box, self.section_box):
            self.form.setRowVisible(box, False)
        self.title.setText("Teacher Attendance")
        self.table.setHorizontalHeaderLabels(["Teacher", "Status"])

    def load_rows(self, day):
        return service.day_sheet(self.engine, day)

    def save_marks(self, day, marks):
        service.save_day(self.engine, day, marks)