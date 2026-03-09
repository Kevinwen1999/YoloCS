import sys
import time
import numpy as np
import mss
import cv2
from ultralytics import YOLO
import socket
import keyboard
from pynput.mouse import Listener, Button
import winsound
import time
import os
import ctypes

# ---------------- CONFIG ----------------
# https://www.kaggle.com/datasets/merfarukgnaydn/counter-strike-2-body-and-head-classification/data
MODEL_PATH = r"C:\YOLO\CS2\runs\detect\train7\weights\best.pt"
IMGSZ = 200
CONF = 0.2

SCREEN_W = 2560
SCREEN_H = 1440
CENTER = (SCREEN_W // 2, SCREEN_H // 2)
FPS = 500
sleep_time = 1 / FPS
CAPTURE_YIELD_EACH_LOOP = True
CAPTURE_THREAD_PRIORITY = "highest"  # "normal" | "above_normal" | "highest"
MSS_USE_RAW_BUFFER = True

# Crop region: center 800x800
CROP_W = 300
CROP_H = 300
CROP_CENTER = (CENTER[0], CENTER[1])
CROP_TOP = int(CENTER[1] - CROP_H // 2)
CROP_LEFT = int(CENTER[0] - CROP_W // 2)

CAPTURE = {
    "top": CROP_TOP,
    "left": CROP_LEFT,
    "width": CROP_W,
    "height": CROP_H
}

CT_HEAD = 2
T_HEAD = 4

DETECTION_DISTANTCE_THRESHOLD = 50

# ----------------------------------------


def set_current_thread_priority(level):
    if os.name != "nt":
        return
    level = str(level).strip().lower()
    priority_map = {
        "normal": 0,
        "above_normal": 1,
        "highest": 2,
    }
    priority = priority_map.get(level)
    if priority is None:
        return

    try:
        handle = ctypes.windll.kernel32.GetCurrentThread()
        ctypes.windll.kernel32.SetThreadPriority(handle, int(priority))
    except Exception:
        pass

def main():
    print("Initialize Start")
    set_current_thread_priority(CAPTURE_THREAD_PRIORITY)
    model = YOLO(MODEL_PATH)
    sct = mss.mss()

    print(f"Finished Initizlizing models")
    mode = 0  # 0=off, 1=T head, 2=CT head
    last_toggle = 0

    aimmode = 0

    def loop():
        nonlocal mode, last_toggle, aimmode

        # Check for XBUTTON_1 (middle mouse button) - using pynput
        if mouse_button_pressed_x2:
            if time.time() - last_toggle > 0.2:
                mode = (mode + 1) % 3
                print(f"Mode: {mode}")
                last_toggle = time.time()
                freq = 500
                if mode == 1:
                    freq = 1000
                elif mode == 2:
                    freq = 2000
                winsound.Beep(freq, 100)

        if mouse_button_pressed_x1:
            if time.time() - last_toggle > 0.2:
                aimmode = (aimmode + 1) % 2
                print(f"AimMode: {aimmode}")
                last_toggle = time.time()
                freq = 600
                if aimmode == 0:
                    freq = 1200
                winsound.Beep(freq, 100)

        CT_AIM = CT_HEAD
        T_AIM = T_HEAD
        if aimmode == 1:
            CT_AIM -= 1
            T_AIM -= 1

        # Rest of your loop logic remains unchanged...
        if mode == 0:
            return

        shot = sct.grab(CAPTURE)
        raw = shot.raw if MSS_USE_RAW_BUFFER else shot.bgra
        frame_bgra = np.frombuffer(raw, dtype=np.uint8).reshape(
            shot.height, shot.width, 4
        )
        frame_crop = cv2.cvtColor(frame_bgra, cv2.COLOR_BGRA2BGR)

        results = model.predict(
            source=frame_crop,
            imgsz=IMGSZ,
            conf=CONF,
            device="cuda",
            verbose=False
        )

        closest = None
        min_dist = float("inf")

        for box in results[0].boxes:
            cls = int(box.cls)
            print(cls)

            # Skip if mode doesn't match class
            if mode == 1 and cls != T_AIM:
                continue
            if mode == 2 and cls != CT_AIM:
                continue
            if mode == 0:
                continue

            x1, y1, x2, y2 = map(int, box.xyxy[0])

            # Map cropped coordinates back to full-screen space
            cx_crop = (x1 + x2) // 2
            cy_crop = (y1 + y2) // 2

            cx_full = CROP_LEFT + cx_crop
            cy_full = CROP_TOP + cy_crop

            dx = cx_full - CENTER[0]
            dy = cy_full - CENTER[1]
            dist = dx * dx + dy * dy

            """ if dist > DETECTION_DISTANTCE_THRESHOLD ** 2:
                continue """

            if dist < min_dist:
                min_dist = dist
                closest = (x1, y1, x2, y2)

        # Log detection info
        if closest and mode != 0:
            cx_crop, cy_crop = (closest[0] + closest[2]) // 2, (closest[1] + closest[3]) // 2
            cx_full = CROP_LEFT + cx_crop
            cy_full = CROP_TOP + cy_crop

            print(f"[DETECTED] Mode {mode}: Head at ({cx_full}, {cy_full}) - Distance: {dist:.1f}")

            dx = cx_full - CENTER[0]
            dy = cy_full - CENTER[1]

            send_mouse_move(dx, dy)
        elif mode != 0:
            print(f"[NO HEAD DETECTED] Mode {mode} AimMode {aimmode}")

    # Create socket client
    def send_mouse_move(x, y):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect(("127.0.0.1", 8080))
            message = f"{x} {y}\n"
            sock.send(message.encode())
            sock.close()
        except Exception as e:
            print(f"Error sending mouse move: {e}")

    # Global flag to track if middle button is pressed

    mouse_button_pressed_x1 = False
    mouse_button_pressed_x2 = False

    def on_click(x, y, button, pressed):
        nonlocal mouse_button_pressed_x1, mouse_button_pressed_x2
        if pressed and button == Button.x2:
            mouse_button_pressed_x2 = True  # Set flag for current frame
        else:
            mouse_button_pressed_x2 = False  # Reset after release

        if pressed and button == Button.x1:
            mouse_button_pressed_x1 = True  # Set flag for current frame
        else:
            mouse_button_pressed_x1 = False  # Reset after release

        

    # Start listening for middle mouse button (XBUTTON_1)
    with Listener(on_click=on_click) as listener:
        while True:
            try:
                if keyboard.is_pressed("insert"):  # Keep insert key to exit
                    break
                loop()
                if CAPTURE_YIELD_EACH_LOOP:
                    time.sleep(0)
                else:
                    time.sleep(sleep_time)
            except KeyboardInterrupt:
                break

if __name__ == "__main__":
    main()
