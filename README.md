# Face Attendance System

A production-ready Face Attendance System using Python, FastAPI, and InsightFace (ArcFace). Designed for local execution on CPU.

## Features
- **High Accuracy Recognition**: Uses ArcFace (buffalo_l model).
- **Anti-spoofing logic**: Temporal consistency checks (N matches in M frames).
- **Admin Panel**: Web-based management for users, camera, and logs.
- **RTSP Support**: Compatible with IP cameras.
- **Attendance Logging**: SQLite database with CSV export.
- **Audio Feedback**: Text-to-speech greeting.

## Requirements
- Windows 10/11
- Python 3.10+ (Tested on 3.12/3.14)
- Webcam or RTSP Camera URL

## Setup

1. **Install Python**: Ensure Python is added to PATH.
2. **Run the App**:
   Double-click `run.bat`. 
   On the first run, it will:
   - Create a virtual environment (`venv`).
   - Install dependencies (`requirements.txt`).
   - Download necessary AI models (~300MB).
3. **Access Dashboard**:
   Open browser to [http://localhost:8000](http://localhost:8000).
   
   **Default Credentials:**
   - User: `admin`
   - Pass: `admin123`
   (Change these in `.env` file)

## Configuration
Edit `.env` file to customize:
- `RTSP_URL`: Set to `0` for webcam, or `rtsp://user:pass@ip:port` for IP camera.
- `DET_THRESH`: Detection confidence (default 0.5).
- `SIM_THRESHOLD`: Recognition similarity (default 0.4).
- `PROCESS_FPS`: Frames per second to process (default 5).

## Usage
1. **Add Users**: Go to Users -> Add User. Follow instructions to capture face samples.
2. **Mark Attendance**: The system continuously monitors the camera feed. When a registered face is detected and confirmed (stable for a few frames), attendance is logged.
3. **View Logs**: Go to Logs to see history and export CSV.

## Troubleshooting
- **Scanner flicker**: Increase `BUFFER_N` in `.env` to require more consistent frames before marking.
- **Slow performance**: Decrease `RESIZE_WIDTH` (e.g. to 480) or `PROCESS_FPS`.
- **Camera not found**: Check `RTSP_URL`. Ensure no other app is using the webcam.
