from datetime import date, datetime, time

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base



class AcademicSession(Base):
    __tablename__ = "academic_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20), unique=True)


class SchoolClass(Base):
    __tablename__ = "classes"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(30), unique=True)


class Section(Base):
    __tablename__ = "sections"
    __table_args__ = (UniqueConstraint("class_id", "name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))
    name: Mapped[str] = mapped_column(String(10))


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint("status IN ('active','withdrawn','graduated')", name="status"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    admission_no: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(100), index=True)
    date_of_birth: Mapped[date]
    gender: Mapped[str] = mapped_column(String(10))
    address: Mapped[str | None] = mapped_column(String(250))
    previous_school: Mapped[str | None] = mapped_column(String(150))
    admission_date: Mapped[date]
    photo_path: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(10), default="active")


class Guardian(Base):
    __tablename__ = "guardians"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str | None] = mapped_column(String(20))
    cnic: Mapped[str | None] = mapped_column(String(15))


class StudentGuardian(Base):
    __tablename__ = "student_guardians"
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), primary_key=True)
    guardian_id: Mapped[int] = mapped_column(ForeignKey("guardians.id"), primary_key=True)
    relation: Mapped[str] = mapped_column(String(20))


class Enrollment(Base):
    """One row per student per session, so class history is never overwritten."""
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("student_id", "session_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    session_id: Mapped[int] = mapped_column(ForeignKey("academic_sessions.id"))
    section_id: Mapped[int] = mapped_column(ForeignKey("sections.id"), index=True)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("id = 1", name="single_admin"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))

class Teacher(Base):
    __tablename__ = "teachers"
    __table_args__ = (
        CheckConstraint("status IN ('active','left')", name="status"),
        CheckConstraint("salary_paisa >= 0", name="salary"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    teacher_no: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str | None] = mapped_column(String(20))
    address: Mapped[str | None] = mapped_column(String(250))
    qualification: Mapped[str | None] = mapped_column(String(150))
    joining_date: Mapped[date]
    salary_paisa: Mapped[int] = mapped_column(default=0)
    status: Mapped[str] = mapped_column(String(10), default="active")

class Subject(Base):
    __tablename__ = "subjects"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)


class ClassSubject(Base):
    __tablename__ = "class_subjects"
    __table_args__ = (UniqueConstraint("class_id", "subject_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))


class TeacherAssignment(Base):
    """subject_id empty means class teacher. Kept separately for every session."""
    __tablename__ = "teacher_assignments"
    __table_args__ = (
        UniqueConstraint("session_id", "section_id", "subject_id"),
        Index("uq_class_teacher", "session_id", "section_id", unique=True,
              sqlite_where=text("subject_id IS NULL")),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("academic_sessions.id"))
    section_id: Mapped[int] = mapped_column(ForeignKey("sections.id"))
    subject_id: Mapped[int | None] = mapped_column(ForeignKey("subjects.id"))
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id"))

class FeeStructure(Base):
    __tablename__ = "fee_structures"
    __table_args__ = (
        UniqueConstraint("session_id", "class_id", "name"),
        CheckConstraint("fee_type IN ('monthly','admission','other')", name="fee_type"),
        CheckConstraint("amount_paisa > 0", name="amount"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("academic_sessions.id"))
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))
    fee_type: Mapped[str] = mapped_column(String(10))
    name: Mapped[str] = mapped_column(String(50))
    amount_paisa: Mapped[int]


class FeeConcession(Base):
    """Monthly discount for one student."""
    __tablename__ = "fee_concessions"
    __table_args__ = (CheckConstraint("amount_paisa >= 0", name="amount"),)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), primary_key=True)
    amount_paisa: Mapped[int]
    reason: Mapped[str] = mapped_column(String(150))

class SchoolSettings(Base):
    __tablename__ = "school_settings"
    __table_args__ = (CheckConstraint("id = 1", name="single_row"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    address: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str] = mapped_column(String(50))



class FeeInvoice(Base):
    __tablename__ = "fee_invoices"
    __table_args__ = (UniqueConstraint("enrollment_id", "period"),
                      CheckConstraint("total_paisa >= 0", name="total"))
    id: Mapped[int] = mapped_column(primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id"))
    period: Mapped[str] = mapped_column(String(60))  # YYYY-MM or charge name
    due_date: Mapped[date]
    total_paisa: Mapped[int]


class FeeInvoiceItem(Base):
    __tablename__ = "fee_invoice_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("fee_invoices.id"), index=True)
    description: Mapped[str] = mapped_column(String(50))
    amount_paisa: Mapped[int]

class FeePayment(Base):
    __tablename__ = "fee_payments"
    __table_args__ = (CheckConstraint("amount_paisa > 0", name="amount"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("fee_invoices.id"), index=True)
    amount_paisa: Mapped[int]
    paid_on: Mapped[date]
    token: Mapped[str] = mapped_column(String(36), unique=True)  # blocks double saves
    void_reason: Mapped[str | None] = mapped_column(String(150))  # set = cancelled


class StudentAttendance(Base):
    __tablename__ = "student_attendance"
    __table_args__ = (
        UniqueConstraint("enrollment_id", "day"),
        CheckConstraint("status IN ('Present','Absent','Leave','Late')", name="status"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id"))
    day: Mapped[date] = mapped_column(index=True)
    status: Mapped[str] = mapped_column(String(10))


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(default=datetime.now)
    action: Mapped[str] = mapped_column(String(50))
    details: Mapped[str] = mapped_column(String(250))


class TeacherAttendance(Base):
    __tablename__ = "teacher_attendance"
    __table_args__ = (
        UniqueConstraint("teacher_id", "day"),
        CheckConstraint("status IN ('Present','Absent','Leave','Late')", name="status"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id"))
    day: Mapped[date] = mapped_column(index=True)
    status: Mapped[str] = mapped_column(String(10))

class Exam(Base):
    __tablename__ = "exams"
    __table_args__ = (UniqueConstraint("session_id", "name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("academic_sessions.id"))
    name: Mapped[str] = mapped_column(String(60))
    exam_type: Mapped[str] = mapped_column(String(20))
    instructions: Mapped[str | None] = mapped_column(String(600))


class ExamSubject(Base):
    """Marks are stored in hundredths, so 37.5 is 3750."""
    __tablename__ = "exam_subjects"
    __table_args__ = (
        UniqueConstraint("exam_id", "class_subject_id"),
        CheckConstraint("total > 0 AND passing >= 0 AND passing <= total", name="marks"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"))
    class_subject_id: Mapped[int] = mapped_column(ForeignKey("class_subjects.id"))
    total: Mapped[int]
    passing: Mapped[int]
    exam_date: Mapped[date | None]
    start_time: Mapped[time | None]
    end_time: Mapped[time | None]


class Mark(Base):
    __tablename__ = "marks"
    __table_args__ = (UniqueConstraint("exam_subject_id", "enrollment_id"),
                      CheckConstraint("obtained >= 0", name="obtained"))
    id: Mapped[int] = mapped_column(primary_key=True)
    exam_subject_id: Mapped[int] = mapped_column(ForeignKey("exam_subjects.id"))
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id"))
    obtained: Mapped[int | None]  # empty = absent

class GradeRule(Base):
    """Each exam keeps its own rules, so old results never change."""
    __tablename__ = "exam_grade_rules"
    __table_args__ = (UniqueConstraint("exam_id", "grade"),
                      CheckConstraint("min_percent BETWEEN 0 AND 100", name="percent"))
    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"))
    grade: Mapped[str] = mapped_column(String(5))
    min_percent: Mapped[int]


class ResultRemark(Base):
    __tablename__ = "result_remarks"
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"), primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), primary_key=True)
    remark: Mapped[str] = mapped_column(String(250))

class MonthlyRecord(Base):
    __tablename__ = "monthly_student_records"
    __table_args__ = (UniqueConstraint("enrollment_id", "month"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id"))
    month: Mapped[str] = mapped_column(String(7))  # YYYY-MM
    exam_id: Mapped[int | None] = mapped_column(ForeignKey("exams.id"))
    homework: Mapped[str] = mapped_column(String(20))
    participation: Mapped[str] = mapped_column(String(20))
    behaviour: Mapped[str] = mapped_column(String(20))
    comment: Mapped[str] = mapped_column(String(400))

class TimetableEntry(Base):
    __tablename__ = "timetable_entries"
    __table_args__ = (
        UniqueConstraint("session_id", "section_id", "weekday", "start_time"),
        CheckConstraint("weekday BETWEEN 0 AND 5", name="weekday"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("academic_sessions.id"))
    section_id: Mapped[int] = mapped_column(ForeignKey("sections.id"))
    weekday: Mapped[int]  # 0 = Monday
    start_time: Mapped[time]
    end_time: Mapped[time]
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    teacher_id: Mapped[int | None] = mapped_column(ForeignKey("teachers.id"))


class SalaryPayment(Base):
    __tablename__ = "salary_payments"
    __table_args__ = (
        CheckConstraint("amount_paisa > 0", name="amount"),
        # one valid payment per teacher per month; cancelled ones stay on record
        Index("uq_salary_month", "teacher_id", "month", unique=True,
              sqlite_where=text("void_reason IS NULL")),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id"))
    month: Mapped[str] = mapped_column(String(7))  # YYYY-MM
    amount_paisa: Mapped[int]
    paid_on: Mapped[date]
    void_reason: Mapped[str | None] = mapped_column(String(150))