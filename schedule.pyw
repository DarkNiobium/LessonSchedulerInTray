#requirements:PyQt6
import sys
import ctypes
from datetime import datetime
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QLabel, 
                             QSystemTrayIcon, QMenu, QFrame, QHBoxLayout)
from PyQt6.QtGui import QIcon, QColor, QPainter, QCursor, QPen, QFont, QPixmap
from PyQt6.QtCore import QTimer, Qt

# --- CONFIG ---
SCHEDULE = [
    {"id": 1, "start": "08:30", "end": "09:15"},
    {"id": 2, "start": "09:25", "end": "10:10"},
    {"id": 3, "start": "10:20", "end": "11:05"},
    {"id": 4, "start": "11:15", "end": "12:00"},
    {"id": 5, "start": "12:40", "end": "13:25"},
    {"id": 6, "start": "13:35", "end": "14:20"},
    {"id": 7, "start": "14:25", "end": "15:10"},
    {"id": 8, "start": "15:15", "end": "16:00"},
]

STYLE_SHEET = """
QWidget { background-color: #282c34; color: #abb2bf; font-family: 'Segoe UI'; font-size: 14px; }
QFrame#Container { background-color: #282c34; border: 1px solid #3e4451; border-radius: 10px; }
QLabel#Header { font-size: 16px; font-weight: bold; color: #61dafb; padding: 10px; }
QFrame#LessonRow { background-color: #21252b; border-radius: 6px; margin: 1px; }
QFrame#LessonRow[active="true"] { border: 1px solid #98c379; background-color: #2c313a; }
QLabel#Status { color: #98c379; font-weight: bold; }
"""

class LessonRow(QFrame):
    def __init__(self, data):
        super().__init__()
        self.setObjectName("LessonRow")
        layout = QHBoxLayout(self)
        self.num = QLabel(f"{data['id']}.")
        self.time = QLabel(f"{data['start']} - {data['end']}")
        self.status = QLabel("")
        self.status.setObjectName("Status")
        layout.addWidget(self.num)
        layout.addWidget(self.time)
        layout.addStretch()
        layout.addWidget(self.status)

    def set_active(self, is_active, text=""):
        self.setProperty("active", is_active)
        self.status.setText(text)
        self.style().unpolish(self)
        self.style().polish(self)

class SchedulePopup(QWidget):
    def __init__(self, tray_parent):
        super().__init__()
        self.tray_parent = tray_parent
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(STYLE_SHEET)

        container = QFrame(self)
        container.setObjectName("Container")
        layout = QVBoxLayout(self)
        layout.addWidget(container)
        
        inner_layout = QVBoxLayout(container)
        self.header = QLabel("Schedule")
        self.header.setObjectName("Header")
        self.header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        inner_layout.addWidget(self.header)

        self.rows = [LessonRow(item) for item in SCHEDULE]
        for row in self.rows: inner_layout.addWidget(row)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1000)
        self.resize(280, 420)

    def refresh(self):
        now = datetime.now().time()
        active_lesson_id = None
        
        for i, item in enumerate(SCHEDULE):
            start = datetime.strptime(item['start'], "%H:%M").time()
            end = datetime.strptime(item['end'], "%H:%M").time()
            if start <= now <= end:
                self.rows[i].set_active(True, "NOW")
                active_lesson_id = item['id']
            else:
                self.rows[i].set_active(False)
        
        self.header.setText(f"Lesson {active_lesson_id} in progress" if active_lesson_id else "Break")
        self.tray_parent.update_icon(active_lesson_id)

    def focusOutEvent(self, event):
        self.hide()

class AppController:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        
        self.tray = QSystemTrayIcon(self.create_icon(None), self.app)
        self.popup = SchedulePopup(self)
        
        menu = QMenu()
        menu.setStyleSheet("QMenu { background: #282c34; color: white; }")
        menu.addAction("Show Schedule", self.toggle)
        menu.addAction("Exit", self.app.quit)
        
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda r: self.toggle() if r == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show()

    def create_icon(self, lesson_num):
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        painter.setPen(QPen(Qt.GlobalColor.white, 4))
        painter.drawEllipse(4, 4, 56, 56)
        
        if lesson_num:
            painter.setFont(QFont("Segoe UI", 32, QFont.Weight.Bold))
            painter.setPen(Qt.GlobalColor.white)
            painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, str(lesson_num))
        else:
            painter.setPen(QPen(Qt.GlobalColor.white, 4))
            painter.drawLine(32, 32, 32, 18)
            painter.drawLine(32, 32, 42, 32)
            
        painter.end()
        return QIcon(pixmap)

    def update_icon(self, lesson_num):
        self.tray.setIcon(self.create_icon(lesson_num))

    def toggle(self):
        if self.popup.isVisible():
            self.popup.hide()
        else:
            pos = QCursor.pos()
            self.popup.move(pos.x() - 140, pos.y() - 440)
            self.popup.show()
            self.popup.activateWindow()

if __name__ == "__main__":
    try: ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('sch.v1')
    except: pass
    ctrl = AppController()
    sys.exit(ctrl.app.exec())
