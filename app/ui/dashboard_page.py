import logging

from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from app.services import dashboard_service
from app.ui.components.stat_card import StatCard


class DashboardPage(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        title = QLabel("Dashboard")
        title.setObjectName("title")
        layout.addWidget(title)

        row = QHBoxLayout()
        self.cards = {}
        for key, text in (("total_students", "Total Students"),
                          ("active_students", "Active Students"),
                         ("total_teachers", "Active Teachers"),
                          ("total_classes", "Total Classes"),
                          ("today_attendance", "Present Today")):
            self.cards[key] = StatCard(text)
            row.addWidget(self.cards[key])
        layout.addLayout(row)

        layout.addWidget(QLabel("Recent Admissions"))
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Admission No", "Name", "Admission Date"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()  # always show current numbers

    def refresh(self):
        try:
            data = dashboard_service.get_summary(self.engine)
        except Exception:
            logging.exception("Dashboard could not load")
            for card in self.cards.values():
                card.value.setText("Error")
            return
        for key, card in self.cards.items():
            card.value.setText(str(data[key]))
        self.table.setRowCount(len(data["recent"]))
        for r, (number, name, admitted) in enumerate(data["recent"]):
            for c, value in enumerate((number, name, admitted.strftime("%d-%m-%Y"))):
                self.table.setItem(r, c, QTableWidgetItem(value))