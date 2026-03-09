import time
import socket
import struct
import threading
import numpy as np
import mss
import cv2
import keyboard

# --------- CONFIG ----------
B_IP = "192.168.1.226"   # <-- set Machine B's LAN IP
B_TCP_PORT = 9000

A_UDP_PORT = 9001

LOCAL_CPP_IP = "127.0.0.1"
LOCAL_CPP_PORT = 8080

SCREEN_W = 2560
SCREEN_H = 1440
CENTER = (SCREEN_W // 2, SCREEN_H // 2)

CROP_W = 500
CROP_H = 500
CROP_TOP = int(CENTER[1] - CROP_H // 2)
CROP_LEFT = int(CENTER[0] - CROP_W // 2)

CAPTURE = {"top": CROP_TOP, "left": CROP_LEFT, "width": CROP_W, "height": CROP_H}

FPS = 60                   # start sane; raise if stable
JPEG_QUALITY = 70
CONF_MIN = 0.25             # ignore low-confidence
MAX_ABS_STEP = 200          # safety clamp on dx/dy per update

CONTROL_B_IP = B_IP
CONTROL_B_PORT = 9002

control_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
mode = 0
aimmode = 0
last_toggle = 0

# --------------------------

def send_control():
    pkt = struct.pack("BB", mode, aimmode)
    control_sock.sendto(pkt, (CONTROL_B_IP, CONTROL_B_PORT))

def update_modes():
    global mode, aimmode, last_toggle

    now = time.time()

    if keyboard.is_pressed("f8") and now - last_toggle > 0.25:
        mode = (mode + 1) % 3
        last_toggle = now
        send_control()

    if keyboard.is_pressed("f9") and now - last_toggle > 0.25:
        aimmode = (aimmode + 1) % 2
        last_toggle = now
        send_control()

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

class CppForwarder:
    """Maintains a persistent TCP connection to your local C++ server."""
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.sock = None

    def connect(self):
        if self.sock:
            return
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((self.host, self.port))
        self.sock = s

    def send_move(self, dx, dy):
        try:
            self.connect()
            msg = f"{int(dx)} {int(dy)}\n".encode()
            self.sock.sendall(msg)
        except Exception:
            # reconnect next time
            try:
                if self.sock:
                    self.sock.close()
            except:
                pass
            self.sock = None

def udp_listener(forwarder: CppForwarder, stop_flag):
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.bind(("0.0.0.0", A_UDP_PORT))
    udp.settimeout(0.25)

    last_frame_id = 0

    while not stop_flag["stop"]:
        try:
            data, _ = udp.recvfrom(1024)
            if len(data) != struct.calcsize("<Ifff"):
                continue

            frame_id, dx, dy, conf = struct.unpack("<Ifff", data)

            # Drop stale
            if frame_id <= last_frame_id:
                continue
            last_frame_id = frame_id

            # Ignore low confidence
            if conf < CONF_MIN:
                continue

            # Safety clamp
            dx = clamp(dx, -MAX_ABS_STEP, MAX_ABS_STEP)
            dy = clamp(dy, -MAX_ABS_STEP, MAX_ABS_STEP)

            forwarder.send_move(dx, dy)

        except socket.timeout:
            continue
        except Exception:
            continue

def main():
    stop_flag = {"stop": False}

    # TCP to B
    tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp.connect((B_IP, B_TCP_PORT))
    tcp.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

    forwarder = CppForwarder(LOCAL_CPP_IP, LOCAL_CPP_PORT)

    # Start UDP listener thread
    t = threading.Thread(target=udp_listener, args=(forwarder, stop_flag), daemon=True)
    t.start()

    sct = mss.mss()

    encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), JPEG_QUALITY]
    frame_interval = 1.0 / FPS
    next_t = time.time()

    print("[A] Capture client started.")
    print("[A] Press INSERT to quit.")

    try:
        while True:
            if keyboard.is_pressed("insert"):
                break

            update_modes()

            # frame pacing
            now = time.time()
            if now < next_t:
                time.sleep(max(0, next_t - now))
            next_t += frame_interval

            img = np.array(sct.grab(CAPTURE))
            frame = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

            ok, buf = cv2.imencode(".jpg", frame, encode_params)
            if not ok:
                continue
            payload = buf.tobytes()

            # send [len][jpg]
            tcp.sendall(struct.pack("<I", len(payload)))
            tcp.sendall(payload)

    finally:
        stop_flag["stop"] = True
        try:
            tcp.close()
        except:
            pass
        print("[A] Stopped.")

if __name__ == "__main__":
    main()
