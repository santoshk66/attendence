import threading
import time
import cv2
import numpy as np
from app.camera import camera
from app.face_engine import face_engine
from app.attendance import attendance_manager
from app.config import Config

class BackgroundProcessor:
    def __init__(self):
        self.running = False
        self.thread = None
        self.latest_frame_annotated = None
        self.lock = threading.Lock()
        
    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self.loop, daemon=True)
        self.thread.start()
        print("BackgroundProcessor started.")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()
            
    def get_latest_frame(self):
        with self.lock:
            if self.latest_frame_annotated is not None:
                return self.latest_frame_annotated.copy()
            return None

    def loop(self):
        while self.running:
            start_time = time.time()
            
            # Get frame
            frame = camera.get_frame()
            if frame is None:
                time.sleep(0.1)
                continue
                
            # Process
            try:
                results = face_engine.process_frame(frame)
                attendance_manager.process_faces(results)
                
                # Draw
                for res in results:
                    bbox = res['bbox']
                    p1 = (int(bbox[0]), int(bbox[1]))
                    p2 = (int(bbox[2]), int(bbox[3]))
                    
                    color = (0, 0, 255) # Red
                    label_text = "Unknown"
                    
                    uid = res.get('user_id')
                    sim = res.get('similarity', 0.0)
                    
                    if uid:
                        color = (0, 255, 0) # Green
                        name = attendance_manager.get_user_name(uid)
                        label_text = f"{name} ({sim:.2f})"
                    
                    cv2.rectangle(frame, p1, p2, color, 2)
                    cv2.putText(frame, label_text, (p1[0], p1[1]-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

                # FPS
                proc_time = time.time() - start_time
                fps = 1.0 / (proc_time + 0.001)
                cv2.putText(frame, f"FPS: {fps:.1f}", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                
                with self.lock:
                    self.latest_frame_annotated = frame
                    
            except Exception as e:
                print(f"Processor Error: {e}")
                
            # Sleep to match target FPS if needed
            elapsed = time.time() - start_time
            target_delay = 1.0 / Config.PROCESS_FPS
            if elapsed < target_delay:
                time.sleep(target_delay - elapsed)

processor = BackgroundProcessor()
