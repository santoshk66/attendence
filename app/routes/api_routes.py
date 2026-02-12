from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import cv2
import time
import pandas as pd
import io
import threading
from app.camera import camera
from app.processor import processor
from app.db import get_db_connection

router = APIRouter(prefix="/api")

def generate_frames():
    """Video streaming generator function."""
    while True:
        frame = processor.get_latest_frame()
        if frame is None:
            # If not ready, maybe yield a waiting frame or original
            raw = camera.get_frame()
            if raw is not None:
                frame = raw
            else:
                time.sleep(0.1)
                continue
        
        ret, buffer = cv2.imencode('.jpg', frame)
        if not ret:
            continue
            
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        
        # Limit streaming FPS to avoid network congestion, independent of processing FPS
        time.sleep(0.04) # ~25 FPS max for viewing

@router.get("/video_feed")
def video_feed():
    """Returns MJPEG stream."""
    return StreamingResponse(generate_frames(), media_type="multipart/x-mixed-replace; boundary=frame")

@router.post("/test_camera")
def test_camera(data: dict):
    """Test standard RTSP URL."""
    url = data.get("url")
    if not url:
        return {"success": False, "message": "No URL provided"}
    
    # Try to open
    try:
        if str(url).isdigit():
            url = int(url)
            
        cap = cv2.VideoCapture(url)
        if cap.isOpened():
            ret, _ = cap.read()
            cap.release()
            if ret:
                return {"success": True, "message": "Connection successful!"}
            else:
                return {"success": False, "message": "Connected but no frame."}
        else:
            return {"success": False, "message": "Could not open stream."}
    except Exception as e:
        return {"success": False, "message": str(e)}

@router.get("/export_logs")
def export_logs():
    """Export logs to CSV."""
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT logs.id, logs.date, logs.status, logs.confidence, logs.timestamp, users.name, users.employee_id FROM logs LEFT JOIN users ON logs.user_id = users.id ORDER BY logs.timestamp DESC", conn)
    conn.close()
    
    stream = io.StringIO()
    df.to_csv(stream, index=False)
    
    response = StreamingResponse(iter([stream.getvalue()]), media_type="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=attendance_logs.csv"
    return response

@router.get("/stats")
def get_stats():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    user_count = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM logs WHERE date = DATE('now')")
    log_count = c.fetchone()[0]
    conn.close()
    return {"user_count": user_count, "log_count": log_count}
