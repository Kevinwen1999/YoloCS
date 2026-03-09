import socketserver
from http.server import BaseHTTPRequestHandler, HTTPServer
import cv2
import numpy as np
import threading
import time

class VideoStreamHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=frame')
        self.end_headers()

        # Open a video capture stream (you can use this for OBS later)
        cap = cv2.VideoCapture("http://localhost:8081/stream")  # ← This is placeholder

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Encode as JPEG
            _, buffer = cv2.imencode('.jpg', frame)
            data = buffer.tobytes()

            self.wfile.write(b'--frame\r\n')
            self.wfile.write(b'Content-Type: image/jpeg\r\n\r\n')
            self.wfile.write(data)
            self.wfile.write(b'\r\n')

            time.sleep(1/30)  # ~30 FPS

    def do_POST(self):
        pass  # Optional for control commands

def start_server():
    server = HTTPServer(("localhost", 8081), VideoStreamHandler)
    print("Worker: HTTP Server running on port 8081...")
    server.serve_forever()

""" if __name__ == "__main__":
    t = threading.Thread(target=start_server)
    t.daemon = True
    t.start()
    time.sleep(2)  # Wait for server to start

    print("Worker: HTTP Server started. Waiting for OBS stream...") """

if __name__ == "__main__":
    start_server()

