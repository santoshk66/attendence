import sys
import os

print("Checking environment...")

try:
    import cv2
    print(f"[OK] OpenCV version: {cv2.__version__}")
except ImportError:
    print("[FAIL] OpenCV not installed.")

try:
    import insightface
    print(f"[OK] InsightFace version: {insightface.__version__}")
except ImportError:
    print("[FAIL] InsightFace not installed.")

try:
    import onnxruntime
    print(f"[OK] ONNX Runtime version: {onnxruntime.__version__}")
    print(f"     Device: {onnxruntime.get_device()}")
except ImportError:
    print("[FAIL] ONNX Runtime not installed.")

try:
    from app.config import Config
    print("[OK] Config loaded.")
except ImportError as e:
    print(f"[{e}] Config load failed. Make sure you are running from project root.")

print("\nAttempting to load/download InsightFace models...")
try:
    from insightface.app import FaceAnalysis
    # Initialize with the same logic as face_engine
    app = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider'])
    app.prepare(ctx_id=0, det_size=(640, 640))
    print("[OK] Model loaded successfully.")
except Exception as e:
    print(f"[FAIL] Model load failed: {e}")
    print("Ensure you have internet connection for first run to download models.")

print("\nSetup verification complete.")
