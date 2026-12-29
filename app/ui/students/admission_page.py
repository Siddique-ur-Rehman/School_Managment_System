import logging
from pathlib import Path

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QComboBox, QDateEdit, QFileDialog, QFormLayout, QHBoxLayout,
                               QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout,
                               QWidget)
from app.ui.students.camera_dialog import CameraDialog
from app.core.paths import get_paths
from app.services import student_service,class_service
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
        self.cnic = QLineEdit()
        self.cnic.setPlaceholderText("17301-1234567-1")
        self.date_of_birth, self.admission_date = QDateEdit(), QDateEdit()
        for box in (self.date_of_birth, self.admission_date):
            box.setCalendarPopup(True)
            box.setDisplayFormat("dd-MM-yyyy")
        for label, field in (("Student name *", self.name), ("Gender", self.gender),
                             ("Date of birth *", self.date_of_birth),
                             ("Father/Guardian *", self.guardian_name),
                             ("Relation", self.relation), ("Phone", self.phone),
                             ("Guardian CNIC", self.cnic),
                             ("Address", self.address),
                             ("Previous school", self.previous_school),
                             ("Admission date *", self.admission_date)):
            form.addRow(label, field)
        self.session_box, self.section_box = QComboBox(), QComboBox()
        form.addRow("Session", self.session_box)
        form.addRow("Class - Section", self.section_box)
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
        camera = QPushButton("Take photo (webcam)")
        camera.clicked.connect(self.take_photo)
        for widget in (self.preview, choose, camera, remove):
            side.addWidget(widget)
        side.addStretch()
        layout.addLayout(side, 1)
        self.clear()
    def showEvent(self, event):
        super().showEvent(event)
        for box, items in ((self.session_box, class_service.sessions(self.engine)),
                           (self.section_box, class_service.sections(self.engine))):
            box.clear()
            box.addItem("Assign later", None)
            for item_id, text in items:
                box.addItem(text, item_id)
    def choose_photo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Student photo", "", "Images (*.jpg *.jpeg *.png)")
        if path:
            self.use_photo(Path(path))

    def take_photo(self):
        try:
            dialog = CameraDialog(self)
        except ValueError as error:
            QMessageBox.warning(self, "Camera", str(error))
            return
        if dialog.exec():
            self.use_photo(dialog.path)

    def use_photo(self, path):
        try:
            data = prepare_photo(path)
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "Photo", str(error))
            return
        pixmap = QPixmap()
        pixmap.loadFromData(data)
        self.photo = path
        self.preview.setPixmap(pixmap.scaled(self.preview.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                             Qt.TransformationMode.SmoothTransformation))

    def remove_photo(self):
        self.photo = None
        self.preview.setText("No photo")

    def clear(self):
        for box in (self.name, self.guardian_name, self.phone, self.address, self.previous_school,self.cnic):
            box.clear()
        self.date_of_birth.setDate(QDate.currentDate().addYears(-6))
        self.admission_date.setDate(QDate.currentDate())
        self.remove_photo()

    def save(self):
        data = {name: getattr(self, name).text() for name in
                ("name", "guardian_name","cnic", "phone", "address", "previous_school")}
        data.update(gender=self.gender.currentText(), relation=self.relation.currentText(),
                    date_of_birth=self.date_of_birth.date().toPython(),
                    admission_date=self.admission_date.date().toPython())
        session_id, section_id = self.session_box.currentData(), self.section_box.currentData()
        if bool(session_id) != bool(section_id):
            QMessageBox.warning(self, "Please check", "Choose both session and class, or neither.")
            return
        try:
            number = student_service.admit_student(self.engine, get_paths(), data, self.photo)
        except ValueError as error:
            QMessageBox.warning(self, "Please check", str(error))
            return
        except Exception:
            logging.exception("Admission failed")
            QMessageBox.critical(self, "Error", "Could not save. See the log file.")
            return
        message = f"Student admitted: {number}"
        if section_id:
            try:
                class_service.assign_by_number(self.engine, number, session_id, section_id)
            except Exception:
                logging.exception("Class assignment failed")
                message += "\nClass not assigned. Use Classes & Sections."
        QMessageBox.information(self, "Saved", message)
        self.clear()