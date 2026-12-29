from datetime import time

from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import (SchoolClass, Section, Subject, Teacher, TeacherAssignment,
                                 TimetableEntry)

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")
ASSIGNED = 0  # "use the teacher assigned to this subject"


def add_period(engine, session_id, section_id, weekdays, start: time, end: time,
               subject_id, teacher_id=ASSIGNED) -> None:
    """Add one period on each chosen day. All days are saved, or none."""
    if not (session_id and section_id and subject_id and weekdays):
        raise ValueError("Choose a session, class and subject. Add subjects to the class first.")
    if end <= start:
        raise ValueError("End time must be after start time.")
    with session_scope(engine) as session:
        if teacher_id == ASSIGNED:
            teacher_id = session.scalar(select(TeacherAssignment.teacher_id).where(
                TeacherAssignment.session_id == session_id,
                TeacherAssignment.section_id == section_id,
                TeacherAssignment.subject_id == subject_id))
        for day in weekdays:
            busy = session.scalars(select(TimetableEntry).where(
                TimetableEntry.session_id == session_id, TimetableEntry.weekday == day,
                TimetableEntry.start_time < end, TimetableEntry.end_time > start)).all()
            if any(e.section_id == section_id for e in busy):
                raise ValueError(f"This class already has a period then on {DAYS[day]}.")
            if teacher_id and any(e.teacher_id == teacher_id for e in busy):
                raise ValueError(f"This teacher is in another class then on {DAYS[day]}.")
            session.add(TimetableEntry(
                session_id=session_id, section_id=section_id, weekday=day, start_time=start,
                end_time=end, subject_id=subject_id, teacher_id=teacher_id))
            session.flush()


def remove_period(engine, entry_id: int) -> None:
    with session_scope(engine) as session:
        session.delete(session.get(TimetableEntry, entry_id))


def grid(engine, session_id, section_id=None, teacher_id=None):
    """Weekly table for a class or a teacher: (title, headers, rows, entry ids)."""
    if not (session_id and (section_id or teacher_id)):
        raise ValueError("Choose a session, and a class or teacher.")
    with session_scope(engine) as session:
        query = (select(TimetableEntry, Subject.name, Teacher.name, SchoolClass.name, Section.name)
                 .join(Subject, Subject.id == TimetableEntry.subject_id)
                 .outerjoin(Teacher, Teacher.id == TimetableEntry.teacher_id)
                 .join(Section, Section.id == TimetableEntry.section_id)
                 .join(SchoolClass, SchoolClass.id == Section.class_id)
                 .where(TimetableEntry.session_id == session_id))
        if teacher_id:
            query = query.where(TimetableEntry.teacher_id == teacher_id)
            title = f"Timetable - {session.get(Teacher, teacher_id).name}"
        else:
            query = query.where(TimetableEntry.section_id == section_id)
            section = session.get(Section, section_id)
            title = (f"Timetable - {session.get(SchoolClass, section.class_id).name} "
                     f"{section.name}")
        cells = {}
        for entry, subject, teacher, school_class, name in session.execute(query):
            other = f"{school_class} {name}" if teacher_id else teacher or "-"
            key = (entry.start_time, entry.end_time)
            cells[key, entry.weekday] = (f"{subject}\n{other}", entry.id)
    times = sorted({key for key, _ in cells})
    rows = [(f"{start:%H:%M} - {end:%H:%M}",
             *(cells.get(((start, end), d), ("", None))[0] for d in range(6)))
            for start, end in times]
    ids = [[None, *(cells.get((key, d), ("", None))[1] for d in range(6))] for key in times]
    return title, ["Time", *DAYS], rows, ids