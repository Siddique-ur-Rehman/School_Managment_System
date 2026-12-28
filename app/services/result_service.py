import logging

from sqlalchemy import delete, select

from app.database.connection import session_scope
from app.database.models import (ClassSubject, Enrollment, Exam, ExamSubject, GradeRule, Mark,
                                 SchoolClass, Section, Student, Subject)
from app.services.exam_service import show_marks

DEFAULT_RULES = "A+=80, A=70, B=60, C=50, D=40, E=33, F=0"


def parse_rules(text: str) -> list[tuple]:
    """'A=70, F=0' -> [('A', 70), ('F', 0)], highest first."""
    try:
        rules = [(g.strip().upper(), int(p)) for g, p in
                 (part.split("=") for part in text.split(",") if part.strip())]
        percents = [p for _, p in rules]
        if (not all(g and len(g) <= 5 and 0 <= p <= 100 for g, p in rules)
                or len({g for g, _ in rules}) != len(rules)
                or len(set(percents)) != len(percents) or 0 not in percents):
            raise ValueError
    except ValueError:
        raise ValueError("Write grades like: A=70, B=60, F=0 (one must start at 0).") from None
    return sorted(rules, key=lambda rule: -rule[1])


def _rules(session, exam_id) -> list[tuple]:
    query = (select(GradeRule.grade, GradeRule.min_percent)
             .where(GradeRule.exam_id == exam_id).order_by(GradeRule.min_percent.desc()))
    rules = [tuple(row) for row in session.execute(query)]
    if not rules:  # first use: freeze the defaults for this exam
        rules = parse_rules(DEFAULT_RULES)
        session.add_all(GradeRule(exam_id=exam_id, grade=g, min_percent=p) for g, p in rules)
    return rules


def get_rules(engine, exam_id) -> str:
    if not exam_id:
        return ""
    with session_scope(engine) as session:
        return ", ".join(f"{g}={p}" for g, p in _rules(session, exam_id))


def save_rules(engine, exam_id, text: str) -> None:
    rules = parse_rules(text)
    if not exam_id:
        raise ValueError("Choose an exam.")
    with session_scope(engine) as session:
        session.execute(delete(GradeRule).where(GradeRule.exam_id == exam_id))
        session.add_all(GradeRule(exam_id=exam_id, grade=g, min_percent=p) for g, p in rules)
    logging.info("Grade rules of exam %s changed to %s", exam_id, rules)


def _data(session, exam_id, section_id):
    """Papers of this class and one result per student."""
    if not (exam_id and section_id):
        raise ValueError("Choose an exam and a class.")
    exam, section = session.get(Exam, exam_id), session.get(Section, section_id)
    papers = session.execute(
        select(ExamSubject, Subject.name)
        .join(ClassSubject, ClassSubject.id == ExamSubject.class_subject_id)
        .join(Subject, Subject.id == ClassSubject.subject_id)
        .where(ExamSubject.exam_id == exam_id, ClassSubject.class_id == section.class_id)
        .order_by(Subject.name)).all()
    if not papers:
        raise ValueError("This exam has no subjects for this class.")
    marks = {(m.enrollment_id, m.exam_subject_id): m.obtained for m in session.scalars(
        select(Mark).where(Mark.exam_subject_id.in_([p.id for p, _ in papers])))}
    students = session.execute(
        select(Enrollment.id, Student).join(Student, Student.id == Enrollment.student_id)
        .where(Enrollment.session_id == exam.session_id, Enrollment.section_id == section_id)
        .order_by(Student.name)).all()
    rules = _rules(session, exam_id)
    total = sum(p.total for p, _ in papers)
    results = []
    for enrollment_id, student in students:
        keys = [(enrollment_id, p.id) for p, _ in papers]
        if student.status != "active" and not any(k in marks for k in keys):
            continue
        entered = all(k in marks for k in keys)
        obtained = sum(marks.get(k) or 0 for k in keys)
        passed = all((marks.get(k) is not None and marks[k] >= p.passing)
                     for k, (p, _) in zip(keys, papers))
        status = "Incomplete" if not entered else "Pass" if passed else "Fail"
        percent = obtained * 100 / total
        grade = next(g for g, minimum in rules if percent >= minimum)
        if status != "Pass":
            grade = "-" if status == "Incomplete" else rules[-1][0]
        results.append({
            "student_id": student.id, "number": student.admission_no, "name": student.name,
            "marks": [show_marks(marks[k]) if k in marks else "-" for k in keys],
            "obtained": obtained, "total": total, "percent": percent, "grade": grade,
            "status": status})
    passed_totals = [r["obtained"] for r in results if r["status"] == "Pass"]
    for r in results:  # equal totals share a position
        r["position"] = (1 + sum(t > r["obtained"] for t in passed_totals)
                         if r["status"] == "Pass" else "-")
    school_class = session.get(SchoolClass, section.class_id)
    title = f"{exam.name} - {school_class.name} {section.name}"
    return title, papers, marks, students, results


def result_sheet(engine, exam_id, section_id):
    """Returns (title, headers, rows)."""
    with session_scope(engine) as session:
        title, papers, _, _, results = _data(session, exam_id, section_id)
        headers = ["Admission No", "Name", *(name for _, name in papers),
                   "Total", "%", "Grade", "Position", "Result"]
        rows = [(r["number"], r["name"], *r["marks"],
                 f"{show_marks(r['obtained'])}/{show_marks(r['total'])}",
                 f"{r['percent']:.1f}", r["grade"], str(r["position"]), r["status"])
                for r in results]
        return f"Result Sheet - {title}", headers, rows


def subject_performance(engine, exam_id, section_id):
    with session_scope(engine) as session:
        title, papers, marks, students, _ = _data(session, exam_id, section_id)
        rows = []
        for paper, name in papers:
            values = [marks[(e, paper.id)] for e, _ in students if (e, paper.id) in marks]
            present = [v for v in values if v is not None]
            passed = sum(v >= paper.passing for v in present)
            rows.append((name, show_marks(max(present)) if present else "-",
                         f"{sum(present) / len(present) / 100:.1f}" if present else "-",
                         str(passed), str(len(values) - passed)))
        return (f"Subject Performance - {title}",
                ["Subject", "Highest", "Average", "Passed", "Failed"], rows)