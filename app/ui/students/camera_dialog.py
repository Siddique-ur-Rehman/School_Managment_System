import tempfile
from pathlib import Path

from PySide6.QtMultimedia import QCamera, QImageCapture, QMediaCaptureSession, QMediaDevices
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import QDialog, QPushButton, QVBoxLayout


class CameraDialog(QDialog):
    """Take one photo. The result is in self.path."""

    def __init__(self, parent=None):
        super().__init__(parent)
        if not QMediaDevices.videoInputs():
            raise ValueError("No camera was found.")
        self.setWindowTitle("Take photo")
        self.resize(640, 520)
        self.path = None
        video, button = QVideoWidget(), QPushButton("Capture")
        layout = QVBoxLayout(self)
        layout.addWidget(video)
        layout.addWidget(button)
        self.camera = QCamera(QMediaDevices.defaultVideoInput())
        self.capture = QImageCapture()
        self.session = QMediaCaptureSession()
        self.session.setCamera(self.camera)
        self.session.setImageCapture(self.capture)
        self.session.setVideoOutput(video)
        self.capture.imageCaptured.connect(self.captured)
        button.clicked.connect(self.capture.capture)
        self.camera.start()

    def captured(self, _id, image):
        target = Path(tempfile.gettempdir()) / "school_capture.jpg"
        if image.save(str(target), "JPG"):
            self.path = target
            self.accept()

    def done(self, result):
        self.camera.stop()
        super().done(result)