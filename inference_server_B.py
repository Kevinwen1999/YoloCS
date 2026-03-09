import socket
import struct
import time
import cv2
import keyboard
import numpy as np
from ultralytics import YOLO
import threading

# --------- CONFIG ----------
MODEL_PATH = r"C:\YOLO\CS2\runs\detect\train7\weights\best.pt"  # adjust on B
IMGSZ = 640
CONF = 0.2
DEVICE = "cuda"  # or "cpu"

TCP_PORT = 9000          # frames in
A_UDP_IP = "192.168.1.154"  # <-- set Machine A's LAN IP
A_UDP_PORT = 9001        # offsets out
CONTROL_PORT = 9002
current_mode = 0
current_aimmode = 0


CROP_W = 500
CROP_H = 500
CROP_CENTER = (CROP_W // 2, CROP_H // 2)

SMOOTHING = 0.35         # optional server-side smoothing
SEND_INTERVAL_MS = 5     # don't spam UDP too hard
# --------------------------

CT_TARGET = 2
T_TARGET = 4

def control_listener():
    global current_mode, current_aimmode

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", CONTROL_PORT))

    while True:
        data, _ = sock.recvfrom(16)
        if len(data) < 2:
            continue

        mode, aimmode = struct.unpack("BB", data[:2])
        current_mode = mode
        current_aimmode = aimmode

def select_target(results, mode: int, aimmode: int,
                  crop_center, conf_min=0.2):
    """
    mode:
      0 = off
      1 = T
      2 = CT

    aimmode:
      0 = normal
      1 = alternative (e.g. body instead of head)

    Returns: (dx, dy, conf) or None
    """

    if mode == 0:
        return None

    CT_AIM = CT_TARGET
    T_AIM = T_TARGET

    if aimmode == 1:
        CT_AIM -= 1
        T_AIM -= 1

    closest = None
    min_dist = float("inf")
    best_conf = 0.0

    boxes = results[0].boxes
    if boxes is None:
        return None

    for box in boxes:
        cls = int(box.cls)
        conf = float(box.conf)

        if conf < conf_min:
            continue

        # Mode filtering
        if mode == 1 and cls != T_AIM:
            continue
        if mode == 2 and cls != CT_AIM:
            continue

        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2

        dx = cx - crop_center[0]
        dy = cy - crop_center[1]
        dist = dx * dx + dy * dy

        if dist < min_dist:
            min_dist = dist
            closest = (dx, dy)
            best_conf = conf

    if closest is None:
        return None

    return closest[0], closest[1], best_conf


def recv_exact(conn, n: int) -> bytes:
    data = b""
    while len(data) < n:
        chunk = conn.recv(n - len(data))
        if not chunk:
            raise ConnectionError("TCP connection closed")
        data += chunk
    return data

def pick_target(results):
    """
    Returns (dx, dy, conf) where dx/dy are relative to crop center.
    Change this logic to pick class filters etc.
    """
    closest = None
    min_dist = float("inf")
    best_conf = 0.0

    boxes = results[0].boxes
    if boxes is None:
        return None

    for box in boxes:
        conf = float(box.conf)
        if conf < CONF:
            continue

        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2

        dx = cx - CROP_CENTER[0]
        dy = cy - CROP_CENTER[1]
        dist = dx*dx + dy*dy

        if dist < min_dist:
            min_dist = dist
            closest = (dx, dy)
            best_conf = conf

    if closest is None:
        return None

    return closest[0], closest[1], best_conf

def main():
    print("[B] Loading model...")
    model = YOLO(MODEL_PATH)
    print("[B] Model loaded.")

    threading.Thread(target=control_listener, daemon=True).start()
    print("[B] Control channel listening")

    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    tcp.bind(("0.0.0.0", TCP_PORT))
    tcp.listen(1)
    print(f"[B] Listening for frames on TCP :{TCP_PORT} ...")

    prev_dx, prev_dy = 0.0, 0.0
    last_send = 0.0
    frame_id = 0

    while True:
        conn, addr = tcp.accept()
        print(f"[B] Connected from {addr}")

        try:
            while True:
                if keyboard.is_pressed("insert"):
                    raise ValueError("ForceQuit")
                # [4 bytes length][jpeg bytes]
                (size,) = struct.unpack("<I", recv_exact(conn, 4))
                jpg = recv_exact(conn, size)

                frame = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
                if frame is None:
                    continue

                results = model.predict(
                    source=frame,
                    imgsz=IMGSZ,
                    conf=CONF,
                    device=DEVICE,
                    verbose=False
                )

                target = select_target(
                    results,
                    mode=current_mode,
                    aimmode=current_aimmode,
                    crop_center=CROP_CENTER,
                    conf_min=CONF
                )
                frame_id += 1

                now = time.time()
                if (now - last_send) * 1000.0 < SEND_INTERVAL_MS:
                    continue

                if target is None:
                    # Send "no target" with confidence 0
                    pkt = struct.pack("<Ifff", frame_id, 0.0, 0.0, 0.0)
                    udp.sendto(pkt, (A_UDP_IP, A_UDP_PORT))
                    last_send = now
                    continue

                dx, dy, conf = target

                # Optional smoothing (server-side)
                # dx = prev_dx + SMOOTHING * (dx - prev_dx)
                # dy = prev_dy + SMOOTHING * (dy - prev_dy)
                dx = dx * SMOOTHING
                dy = dy * SMOOTHING
                prev_dx, prev_dy = dx, dy

                pkt = struct.pack("<Ifff", frame_id, float(dx), float(dy), float(conf))
                udp.sendto(pkt, (A_UDP_IP, A_UDP_PORT))
                last_send = now

        except Exception as e:
            print(f"[B] Connection ended: {e}")
        finally:
            conn.close()

if __name__ == "__main__":
    main()
