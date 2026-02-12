import time
import datetime
from collections import deque
import threading
import pyttsx3
from app.db import log_attendance, get_db_connection
from app.config import Config

class AttendanceManager:
    def __init__(self):
        # History: deque of sets, where each set contains user_ids found in that frame
        # maxlen = N frames
        self.history = deque(maxlen=Config.BUFFER_M)
        
        # Cooldown: {user_id: last_logged_timestamp}
        self.cooldowns = {}
        
        # TTS Engine
        self.enable_audio = Config.ENABLE_AUDIO
        self.tts_lock = threading.Lock()

    def process_faces(self, faces):
        """
        faces: list of dicts from face_engine
        Each dict has 'user_id', 'similarity', etc.
        """
        current_frame_users = set()
        
        for face in faces:
            uid = face.get('user_id')
            if uid is not None:
                current_frame_users.add(uid)
                # We can also track confidence here if needed
        
        self.history.append(current_frame_users)
        
        # Check for confirmation
        # For each user in current frame, check if they exist in >= BUFFER_N of last BUFFER_M frames
        for uid in current_frame_users:
            occurrences = sum(1 for frame_set in self.history if uid in frame_set)
            
            if occurrences >= Config.BUFFER_N:
                # Get max confidence for this user in current frame
                conf = 0.0
                for f in faces:
                    if f.get('user_id') == uid:
                        conf = f.get('similarity', 0.0)
                        break
                self.mark_attendance(uid, conf)

    def mark_attendance(self, user_id, confidence):
        now = time.time()
        
        # Check cooldown
        last_time = self.cooldowns.get(user_id, 0)
        if now - last_time < Config.COOLDOWN_SECONDS:
            return 
            
        # Log to DB
        log_attendance(user_id, status='IN', confidence=confidence)
        self.cooldowns[user_id] = now
        
        # Get user name for TTS
        name = self.get_user_name(user_id)
        print(f"Attendance Marked: {name} (ID: {user_id})")
        
        if self.enable_audio:
            self.speak_greeting(name)

    def get_user_name(self, user_id):
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT name FROM users WHERE id = ?", (user_id,))
        row = c.fetchone()
        conn.close()
        return row['name'] if row else "Unknown"

    def speak_greeting(self, name):
        def _speak():
            try:
                # Re-init engine inside thread to avoid loop issues
                engine = pyttsx3.init()
                engine.say(f"Welcome, {name}")
                engine.runAndWait()
            except Exception as e:
                print(f"TTS Error: {e}")
        
        threading.Thread(target=_speak, daemon=True).start()

attendance_manager = AttendanceManager()
