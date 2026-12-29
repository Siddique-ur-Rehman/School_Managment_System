from PySide6.QtWidgets import QTabWidget

from app.ui.school_page import SchoolPage
from app.ui.settings_page import SettingsPage
from app.ui.backup_page import BackupPage


class SettingsTabs(QTabWidget):
    def __init__(self, engine):
        super().__init__()
        self.addTab(SchoolPage(engine), "School")
        self.addTab(SettingsPage(engine), "Password")
        self.addTab(BackupPage(engine), "Backup & Restore")