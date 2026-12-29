import logging

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app.services.dashboard_finance_service import finance_summary
from app.ui.components.stat_card import StatCard
from app.ui.fees.fees_page import fill_table, make_table
from app.utils.money import rupees


class DashboardFinance(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.collected, self.pending = StatCard("Collected This Month"), StatCard("Pending Fees")
        row.addWidget(self.collected)
        row.addWidget(self.pending)
        layout.addLayout(row)
        self.figure = Figure(figsize=(6, 2.5), layout="tight")
        layout.addWidget(FigureCanvasQTAgg(self.figure), 2)
        layout.addWidget(QLabel("Upcoming Examinations"))
        self.table = make_table(["Exam", "Class", "Starts"])
        layout.addWidget(self.table, 1)

    def showEvent(self, event):
        super().showEvent(event)
        try:
            data = finance_summary(self.engine)
        except Exception:
            logging.exception("Dashboard fees failed")
            self.collected.value.setText("Error")
            return
        self.collected.value.setText(rupees(data["collected"]))
        self.pending.value.setText(rupees(data["pending"]))
        self.figure.clear()
        axes = self.figure.add_subplot()
        axes.bar([m for m, _ in data["months"]], [v / 100 for _, v in data["months"]],
                 color="#2563eb")
        axes.set_title("Fee collection (Rs), last 6 months")
        self.figure.canvas.draw_idle()
        fill_table(self.table, data["upcoming"])