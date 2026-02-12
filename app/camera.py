import cv2
import threading
import time
from app.config import Config

class Camera:
    def __init__(self):
        self.rtsp_url = Config.RTSP_URL
        self.cap = None
        self.frame = None
        self.running = False
        self.lock = threading.Lock()
        self.thread = None
        self.last_frame_time = 0

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self.update, daemon=True)
        self.thread.start()
        print(f"Camera started with source: {self.rtsp_url}")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()
        if self.cap:
            self.cap.release()

    def update(self):
        while self.running:
            if self.cap is None or not self.cap.isOpened():
                try:
                    self.cap = cv2.VideoCapture(self.rtsp_url)
                    if not self.cap.isOpened():
                        print("Camera unable to open. Retrying in 5s...")
                        time.sleep(5)
                        continue
                except Exception as e:
                    print(f"Camera connection error: {e}")
                    time.sleep(5)
                    continue

            ret, frame = self.cap.read()
            if not ret:
                print("Camera frame read failed. Reconnecting...")
                self.cap.release()
                self.cap = None
                time.sleep(1)
                continue

            # Resize if needed to save bandwidth/processing
            if Config.RESIZE_WIDTH:
                h, w = frame.shape[:2]
                new_w = Config.RESIZE_WIDTH
                new_h = int(h * (new_w / w))
                frame = cv2.resize(frame, (new_w, new_h))

            with self.lock:
                self.frame = frame
                self.last_frame_time = time.time()
            
            # Limit capture FPS to avoid busy loop if camera is fast
            # time.sleep(0.01) 

    def get_frame(self):
        with self.lock:
            return self.frame.copy() if self.frame is not None else None

    def set_source(self, new_url):
        self.stop()
        try:
            # Check if it's an int (webcam index)
            self.rtsp_url = int(new_url)
        except ValueError:
            self.rtsp_url = new_url
        self.start()

camera = Camera()
