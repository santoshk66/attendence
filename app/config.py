import os
from dotenv import load_dotenv

# Load .env
load_dotenv()

class Config:
    # Security
    SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-key")
    ADMIN_USER = os.getenv("ADMIN_USER", "admin")
    ADMIN_PASS = os.getenv("ADMIN_PASS", "admin")

    # Paths
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATA_DIR = os.path.join(BASE_DIR, "data")
    FACES_DIR = os.path.join(DATA_DIR, "faces")
    DB_PATH = os.path.join(DATA_DIR, "attendance.db")
    
    # Camera
    RTSP_URL = os.getenv("RTSP_URL", "0")
    try:
        RTSP_URL = int(RTSP_URL)
    except ValueError:
        pass # It's a string URL

    # Recognition
    # DET_THRESH: Confidence threshold for face detection
    DET_THRESH = float(os.getenv("DET_THRESH", "0.5"))
    # REC_THRESH: Not always used directly if we just use embedding matching, but good to have.
    REC_THRESH = float(os.getenv("REC_THRESH", "0.5"))
    
    # SIM_THRESHOLD: Cosine similarity threshold.
    # InsightFace ArcFace embeddings are normalized.
    # Dot product (cosine similarity) range: -1 to 1.
    # Thresholds: 0.3 (loose), 0.4 (normal), 0.5 (strict).
    SIM_THRESHOLD = float(os.getenv("SIM_THRESHOLD", "0.4"))

    PROCESS_FPS = int(os.getenv("PROCESS_FPS", "5"))
    RESIZE_WIDTH = int(os.getenv("RESIZE_WIDTH", "640"))

    # Attendance Logic
    BUFFER_M = int(os.getenv("BUFFER_M", "10")) # Size of the sliding window
    BUFFER_N = int(os.getenv("BUFFER_N", "5"))  # Min detections in window to confirm
    COOLDOWN_SECONDS = int(os.getenv("COOLDOWN_SECONDS", "60"))

    # Audio
    ENABLE_AUDIO = True

# Ensure data directories exist
os.makedirs(Config.FACES_DIR, exist_ok=True)
