import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QFormLayout, QListWidget, QListWidgetItem,
                               QMessageBox, QPushButton, QVBoxLayout, QWidget)

from app.core.paths import get_paths
from app.services import class_service, promotion_service
from app.services.backup_service import create_backup


class PromotionPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.from_session, self.from_section = QComboBox(), QComboBox()
        self.to_session, self.to_section = QComboBox(), QComboBox()
        for label, box in (("Current session", self.from_session),
                           ("Current section", self.from_section),
                           ("New session", self.to_session), ("New section", self.to_section)):
            form.addRow(label, box)
        layout.addLayout(form)
        self.students = QListWidget()
        layout.addWidget(self.students)
        for text, action in (("Promote ticked students", self.promote),
                             ("Graduate ticked students", self.graduate)):
            button = QPushButton(text)
            button.clicked.connect(action)
            layout.addWidget(button)
        self.from_session.currentIndexChanged.connect(self.show_students)
        self.from_section.currentIndexChanged.connect(self.show_students)

    def showEvent(self, event):
        super().showEvent(event)
        self.reload()

    def reload(self):
        sessions = class_service.sessions(self.engine)
        sections = class_service.sections(self.engine)
        for box, items in ((self.from_session, sessions), (self.to_session, sessions),
                           (self.from_section, sections), (self.to_section, sections)):
            selected = box.currentData()
            box.blockSignals(True)
            box.clear()
            for item_id, text in items:
                box.addItem(text, item_id)
            box.setCurrentIndex(max(box.findData(selected), 0) if items else -1)
            box.blockSignals(False)
        self.show_students()

    def show_students(self):
        self.students.clear()
        for student_id, label in promotion_service.students_in(
                self.engine, self.from_session.currentData(), self.from_section.currentData()):
            item = QListWidgetItem(label, self.students)
            item.setData(Qt.ItemDataRole.UserRole, student_id)
            item.setCheckState(Qt.CheckState.Checked)

    def ticked(self):
        items = (self.students.item(i) for i in range(self.students.count()))
        return [i.data(Qt.ItemDataRole.UserRole) for i in items
                if i.checkState() == Qt.CheckState.Checked]

    def _run(self, question, action):
        ids = self.ticked()
        if not ids:
            QMessageBox.warning(self, "Please check", "Tick at least one student.")
            return
        if QMessageBox.question(self, "Confirm", question.format(len(ids))) != QMessageBox.StandardButton.Yes:
            return
        try:
            create_backup(get_paths(), "prepromotion")
            message = action(ids)
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("Promotion failed")
            QMessageBox.critical(self, "Error", "Nothing was changed. See the log file.")
            return
        QMessageBox.information(self, "Done", message)
        self.reload()

    def promote(self):
        def action(ids):
            count = promotion_service.promote(
                self.engine, ids, self.from_session.currentData(),
                self.to_session.currentData(), self.to_section.currentData())
            return f"{count} promoted. {len(ids) - count} already had a class in that session."
        self._run("Promote {} students?", action)

    def graduate(self):
        def action(ids):
            promotion_service.graduate(self.engine, ids)
            return f"{len(ids)} students graduated."
        self._run("Mark {} students as graduated?", action)