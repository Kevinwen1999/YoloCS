import sys
import threading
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
import subprocess

# ---------------- CONFIG ----------------
MODEL_PATH = r"C:\YOLO\CS2\runs\detect\train7\weights\best.pt"
IMGSZ = 640
CONF = 0.2

SCREEN_W = 1280
SCREEN_H = 720
FRAME_SIZE = SCREEN_W * SCREEN_H * 3
CENTER = (SCREEN_W // 2, SCREEN_H // 2)
FPS = 500
sleep_time = 1 / FPS

# Crop region: center 600x600
CROP_W = 600
CROP_H = 600
CROP_TOP = int(SCREEN_H // 2 - CROP_H // 2)
CROP_LEFT = int(SCREEN_W // 2 - CROP_W // 2)

CT_TARGET = 2
T_TARGET = 4



# ----------------------------------------

def main():
    model = YOLO(MODEL_PATH)

    # Create socket to receive frames from Game Machine (via HTTP server)
    ffmpeg = subprocess.Popen([
        "ffmpeg",
        "-fflags", "nobuffer",
        "-flags", "low_delay",
        "-probesize", "32",
        "-analyzeduration", "0",
        "-i", "srt://127.0.0.1:9000?mode=listener&latency=20",
        "-an", "-sn",
        "-s", f"{SCREEN_W}x{SCREEN_H}",
        "-pix_fmt", "bgr24",
        "-f", "rawvideo",
        "pipe:1"
    ], stdout=subprocess.PIPE, bufsize=10**8)

    latest_frame = None
    frame_lock = threading.Lock()
    running = True

    def ffmpeg_reader():
        nonlocal latest_frame, running
        while running:
            raw = ffmpeg.stdout.read(FRAME_SIZE)
            if len(raw) != FRAME_SIZE:
                break

            frame = np.frombuffer(raw, np.uint8).reshape((SCREEN_H, SCREEN_W, 3))

            with frame_lock:
                latest_frame = frame  # overwrite old frame

    threading.Thread(target=ffmpeg_reader, daemon=True).start()

    print("Worker: Connected to video stream on port 8081...")

    mode = 0
    last_toggle = 0

    def loop():
        nonlocal mode, last_toggle, latest_frame

        if mouse_button_pressed:
            if time.time() - last_toggle > 0.3:
                mode = (mode + 1) % 3
                print(f"Mode: {mode}")
                last_toggle = time.time()

        # Read frame from HTTP server
        try:

            with frame_lock:
                if latest_frame is None:
                    return
                frame_full = latest_frame.copy()

            print("Frame received", frame_full.shape)

            # Crop
            frame_crop = frame_full[
                CROP_TOP:CROP_TOP + CROP_H,
                CROP_LEFT:CROP_LEFT + CROP_W
            ]
            
            """ cv2.imshow("Debug - Frame Crop", frame_crop)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                print("Exiting debug window") """

            results = model.predict(
                source=frame_crop,
                imgsz=IMGSZ,
                conf=CONF,
                device="cuda",
                verbose=False
            )

            # ... rest of your YOLO logic unchanged ...

            closest = None
            min_dist = float("inf")

            for box in results[0].boxes:
                cls = int(box.cls)
                print(cls)

                # Skip if mode doesn't match class
                if mode == 1 and cls != T_TARGET:
                    continue
                if mode == 2 and cls != CT_TARGET:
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

                # Send mouse movement to Game Machine
                # inside loop, after computing dx, dy in frame coordinates
                # dx = dx * (2560 / SCREEN_W)
                # dy = dy * (1440 / SCREEN_H)
                send_mouse_move(dx, dy)
            elif mode != 0:
                print(f"[NO HEAD DETECTED] Mode {mode}")

        except Exception as e:
            print(f"Error in loop: {e}")
            return

    def send_mouse_move(x, y):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect(("localhost", 8080))  # ← Send to Game Machine
            message = f"{x} {y}\n"
            sock.send(message.encode())
            sock.close()
        except Exception as e:
            print(f"Error sending mouse move: {e}")

    # Global flag for middle button
    mouse_button_pressed = False

    def on_click(x, y, button, pressed):
        nonlocal mouse_button_pressed
        if pressed and button == Button.x2:
            mouse_button_pressed = True
        else:
            mouse_button_pressed = False

    with Listener(on_click=on_click) as listener:
        while True:
            try:
                if keyboard.is_pressed("insert"):
                    break
                loop()
                time.sleep(sleep_time)
            except KeyboardInterrupt:
                break

if __name__ == "__main__":
    main()
