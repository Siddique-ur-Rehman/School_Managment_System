import logging
from pathlib import Path

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QComboBox, QDateEdit, QFileDialog, QFormLayout, QHBoxLayout,
                               QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout,
                               QWidget)

from app.core.paths import get_paths
from app.services import student_service
from app.services.image_service import prepare_photo


class AdmissionPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        self.photo = None
        layout = QHBoxLayout(self)

        form = QFormLayout()
        title = QLabel("New Admission")
        title.setObjectName("title")
        form.addRow(title)
        self.name, self.guardian_name, self.phone = QLineEdit(), QLineEdit(), QLineEdit()
        self.address, self.previous_school = QLineEdit(), QLineEdit()
        self.gender, self.relation = QComboBox(), QComboBox()
        self.gender.addItems(["Male", "Female"])
        self.relation.addItems(["Father", "Mother", "Guardian"])
        self.date_of_birth, self.admission_date = QDateEdit(), QDateEdit()
        for box in (self.date_of_birth, self.admission_date):
            box.setCalendarPopup(True)
            box.setDisplayFormat("dd-MM-yyyy")
        for label, field in (("Student name *", self.name), ("Gender", self.gender),
                             ("Date of birth *", self.date_of_birth),
                             ("Father/Guardian *", self.guardian_name),
                             ("Relation", self.relation), ("Phone", self.phone),
                             ("Address", self.address),
                             ("Previous school", self.previous_school),
                             ("Admission date *", self.admission_date)):
            form.addRow(label, field)
        save = QPushButton("Save admission")
        save.clicked.connect(self.save)
        form.addRow(save)
        layout.addLayout(form, 2)

        side = QVBoxLayout()
        self.preview = QLabel()
        self.preview.setFixedSize(210, 280)
        self.preview.setObjectName("photo")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        choose, remove = QPushButton("Choose photo"), QPushButton("Remove photo")
        choose.clicked.connect(self.choose_photo)
        remove.clicked.connect(self.remove_photo)
        for widget in (self.preview, choose, remove):
            side.addWidget(widget)
        side.addStretch()
        layout.addLayout(side, 1)
        self.clear()

    def choose_photo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Student photo", "", "Images (*.jpg *.jpeg *.png)")
        if not path:
            return
        try:
            data = prepare_photo(Path(path))
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "Photo", str(error))
            return
        pixmap = QPixmap()
        pixmap.loadFromData(data)
        self.photo = Path(path)
        self.preview.setPixmap(pixmap.scaled(self.preview.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                             Qt.TransformationMode.SmoothTransformation))

    def remove_photo(self):
        self.photo = None
        self.preview.setText("No photo")

    def clear(self):
        for box in (self.name, self.guardian_name, self.phone, self.address, self.previous_school):
            box.clear()
        self.date_of_birth.setDate(QDate.currentDate().addYears(-6))
        self.admission_date.setDate(QDate.currentDate())
        self.remove_photo()

    def save(self):
        data = {name: getattr(self, name).text() for name in
                ("name", "guardian_name", "phone", "address", "previous_school")}
        data.update(gender=self.gender.currentText(), relation=self.relation.currentText(),
                    date_of_birth=self.date_of_birth.date().toPython(),
                    admission_date=self.admission_date.date().toPython())
        try:
            number = student_service.admit_student(self.engine, get_paths(), data, self.photo)
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("Admission failed")
            QMessageBox.critical(self, "Error", "Could not save. See the log file.")
            return
        QMessageBox.information(self, "Saved", f"Student admitted: {number}")
        self.clear()