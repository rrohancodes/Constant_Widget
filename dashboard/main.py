from asyncio import tasks
import sys
import json
import os

APP_DIR = os.path.join(os.getenv("APPDATA"), "ProductivityDashboard")
TODO_FILE = os.path.join(APP_DIR, "todos.json")
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication,
    QLabel,
    QWidget,
    QVBoxLayout,
    QListWidget,
    QCalendarWidget,
    QLineEdit,
    QPushButton,
    QListWidgetItem,
)
from PyQt5.QtCore import QTimer, QTime, Qt, QDate
from PyQt5.QtGui import QTextCharFormat, QColor
from services.contest_api import get_all_contests


class Dashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, False)
        self.setWindowTitle("Productivity Dashboard")
        self.setGeometry(100, 100, 320, 480)
        self.activateWindow()
        self.raise_()
        layout = QVBoxLayout()

        # ⏰ Clock
        self.clock_label = QLabel("", self)
        layout.addWidget(self.clock_label)

        # 🏆 Contest List
        self.contest_list = QListWidget()
        layout.addWidget(self.contest_list)

        # 📅 Calendar
        self.calendar = QCalendarWidget()
        layout.addWidget(self.calendar)

        # 📌 Event List (for selected date)
        self.event_list = QListWidget()
        layout.addWidget(self.event_list)

        # 📝 Todo Input
        self.todo_input = QLineEdit()
        self.todo_input.setPlaceholderText("Enter a task...")
        layout.addWidget(self.todo_input)

        # ➕ Add Button
        self.add_btn = QPushButton("Add Task")
        layout.addWidget(self.add_btn)

        # 📋 Todo List
        self.todo_list = QListWidget()
        layout.addWidget(self.todo_list)

        self.add_btn.clicked.connect(self.add_task)
        self.calendar.clicked.connect(self.show_selected_date)
        self.todo_list.itemChanged.connect(self.save_tasks)

        self.setLayout(layout)

        # ⏱ Clock Timer (1 sec)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)

        # 🔄 Contest Fetch Timer (15 min)
        self.contest_timer = QTimer(self)
        self.contest_timer.timeout.connect(self.update_contests)
        self.contest_timer.start(900000)

        # ⚡ Fast refresh for countdown (1 min)
        self.fast_timer = QTimer(self)
        self.fast_timer.timeout.connect(self.update_contests)
        self.fast_timer.start(60000)

        # Initial load
        self.update_clock()
        self.update_contests()
        self.load_tasks()

        self.setStyleSheet("""
    QWidget {
        background-color: rgba(30, 30, 30, 180);
        color: white;
        font-size: 12px;
        border-radius: 10px;
    }

    QListWidget, QLineEdit {
        background-color: rgba(50, 50, 50, 200);
        border: none;
        border-radius: 5px;
    }

    QPushButton {
        background-color: rgba(70, 70, 70, 200);
        border: none;
        padding: 5px;
    }

    QCalendarWidget QWidget {
        background-color: rgba(39, 26, 33, 0.8);
        color: white;
    }

    QCalendarWidget QAbstractItemView {
        background-color: rgba(50, 50, 50, 200);
        selection-background-color: #2ecc88;
        selection-color: black;
    }

    QCalendarWidget QToolButton {
        background-color: rgba(60, 60, 60, 200);
        color: white;
        border: none;
    }
""")

    def add_task(self):
        task = self.todo_input.text().strip()

        if task:
            item = QListWidgetItem(task)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)

            self.todo_list.addItem(item)
            self.todo_input.clear()
            self.save_tasks()

    def update_clock(self):
        current_time = QTime.currentTime().toString("hh:mm:ss")
        self.clock_label.setText(current_time)

    def update_contests(self):
        contests = get_all_contests()
        self.contests = contests

        self.contest_list.clear()

        if not contests:
            self.contest_list.addItem("No contests found ❌")
            return

        now = datetime.now().timestamp()
        contests.sort(key=lambda x: x["start"])

        for contest in contests:
            name = contest["name"]
            start = contest["start"]

            remaining = int(start - now)
            if remaining > 0:
                hours = remaining // 3600
                minutes = (remaining % 3600) // 60
                if remaining < 3600:
                    time_str = f"🔥 {hours}h {minutes}m LEFT"
                else:
                    time_str = f"{hours}h {minutes}m left"
            else:
                time_str = "Started"

            site = contest["site"]
            self.contest_list.addItem(f"[{site}] {name} → {time_str}")
        self.highlight_contests()

    def show_selected_date(self, date):
        selected = date.toString("yyyy-MM-dd")
        self.event_list.clear()

        if not hasattr(self, "contests"):
            self.event_list.addItem("No data yet")
            return

        found = False
        for contest in self.contests:
            contest_date = datetime.fromtimestamp(
                contest["start"]
            ).strftime("%Y-%m-%d")
            if contest_date == selected:
                self.event_list.addItem(contest["name"])
                found = True

        if not found:
            self.event_list.addItem("No contests")

    def load_tasks(self):
        if not os.path.exists(TODO_FILE):
            return
        try:
            with open(TODO_FILE, "r") as f:
                tasks = json.load(f)
        except:
            tasks = []

        self.todo_list.clear()

        for task in tasks:
            if isinstance(task, dict):
                text = task["text"]
                done = task.get("done", False)
            else:
                text = task
                done = False

            item = QListWidgetItem(text)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if done else Qt.Unchecked)
            self.todo_list.addItem(item)

    def save_tasks(self):
        os.makedirs(APP_DIR, exist_ok=True)

        tasks = []

        for i in range(self.todo_list.count()):
            item = self.todo_list.item(i)
            tasks.append({
                "text": item.text(),
                "done": item.checkState() == Qt.Checked
            })

        with open(TODO_FILE, "w") as f:
            json.dump(tasks, f)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Delete:
            selected = self.todo_list.currentRow()
            if selected >= 0:
                self.todo_list.takeItem(selected)
                self.save_tasks()
        elif event.key() == Qt.Key_Escape:
            self.close() 

    def highlight_contests(self):
        if not hasattr(self, "contests"):
            return

        format_obj = QTextCharFormat()
        format_obj.setBackground(QColor("grey"))

        for contest in self.contests:
            date = datetime.fromtimestamp(contest["start"])
            qt_date = QDate(date.year, date.month, date.day)
            self.calendar.setDateTextFormat(qt_date, format_obj)

    def mousePressEvent(self, event):
        self.activateWindow()   # 👈 force focus
        if event.button() == Qt.LeftButton:
            self.dragPos = event.globalPos()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton:
            self.move(self.pos() + event.globalPos() - self.dragPos)
            self.dragPos = event.globalPos()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Dashboard()
    window.show()
    sys.exit(app.exec_())
