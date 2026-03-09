import sys
import time
import numpy as np
import mss
import cv2
from ultralytics import YOLO
import keyboard
import pyautogui  # <-- NEW: for mouse control

from PyQt5.QtWidgets import QApplication, QWidget
from PyQt5.QtGui import QPainter, QColor, QPen
from PyQt5.QtCore import Qt, QRect, QTimer

# ---------------- CONFIG ----------------
MODEL_PATH = r"C:\YOLO\CS2\runs\detect\train7\weights\best.pt"
IMGSZ = 640
CONF = 0.2

SCREEN_W = 2560
SCREEN_H = 1440
CENTER = (SCREEN_W // 2, SCREEN_H // 2)

CAPTURE = {
    "top": 0,
    "left": 0,
    "width": SCREEN_W,
    "height": SCREEN_H
}

CT_HEAD = 1
T_HEAD = 3
# ----------------------------------------


class Overlay(QWidget):
    def __init__(self):
        super().__init__()
        self.boxes = []
        self.closest = None

        self.setWindowFlags(
            Qt.WindowStaysOnTopHint |
            Qt.FramelessWindowHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.showFullScreen()

    def update_data(self, boxes, closest):
        self.boxes = boxes
        self.closest = closest
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)

        # normal boxes
        pen = QPen(QColor(0, 255, 0, 160))
        pen.setWidth(2)
        painter.setPen(pen)

        for x1, y1, x2, y2 in self.boxes:
            painter.drawRect(QRect(x1, y1, x2 - x1, y2 - y1))

        # closest target highlight
        if self.closest:
            x1, y1, x2, y2 = self.closest
            pen = QPen(QColor(255, 0, 0, 220))
            pen.setWidth(3)
            painter.setPen(pen)
            painter.drawRect(QRect(x1, y1, x2 - x1, y2 - y1))
            painter.drawLine(CENTER[0], CENTER[1], (x1 + x2) // 2, (y1 + y2) // 2)


def main():
    app = QApplication(sys.argv)
    overlay = Overlay()

    model = YOLO(MODEL_PATH)
    sct = mss.mss()

    mode = 0  # 0=off, 1=T head, 2=CT head
    last_toggle = 0

    def loop():
        nonlocal mode, last_toggle

        # toggle on END key
        if keyboard.is_pressed("end"):
            if time.time() - last_toggle > 0.3:
                mode = (mode + 1) % 3
                print(f"Mode: {mode}")
                last_toggle = time.time()

        img = np.array(sct.grab(CAPTURE))
        frame = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

        results = model.predict(
            source=frame,
            imgsz=IMGSZ,
            conf=CONF,
            device="cuda",
            verbose=False
        )

        boxes = []
        closest = None
        min_dist = float("inf")

        for box in results[0].boxes:
            cls = int(box.cls)
            if mode == 1 and cls != T_HEAD:
                continue
            if mode == 2 and cls != CT_HEAD:
                continue
            if mode == 0:
                continue

            x1, y1, x2, y2 = map(int, box.xyxy[0])
            boxes.append((x1, y1, x2, y2))

            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2
            dist = (cx - CENTER[0]) ** 2 + (cy - CENTER[1]) ** 2

            if dist < min_dist:
                min_dist = dist
                closest = (x1, y1, x2, y2)

        # Update overlay with detected boxes and closest target
        overlay.update_data(boxes, closest)

        # Move mouse to center of closest box if it exists and mode is active
        if closest and mode != 0:
            cx, cy = (closest[0] + closest[2]) // 2, (closest[1] + closest[3]) // 2
            pyautogui.moveTo(cx, cy)  # <-- NEW: move mouse to center of box

    timer = QTimer()
    timer.timeout.connect(loop)
    timer.start(0)

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()