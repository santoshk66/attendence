@echo off
SETLOCAL

cd /d %~dp0

IF NOT EXIST ".env" (
    echo [INFO] .env not found. Creating from .env.example...
    copy .env.example .env
    echo [INFO] Please edit .env to set your RTSP_URL and credentials!
    pause
)

    echo [INFO] Creating virtual environment...
    python -m venv venv
    IF %ERRORLEVEL% NEQ 0 (
        echo [ERROR] Failed to create venv. Ensure python is installed and available in PATH.
        pause
        exit /b %ERRORLEVEL%
    )
)

call venv\Scripts\activate

echo [INFO] Installing/Verifying requirements...
python -m pip install --upgrade pip
pip install -r requirements.txt
IF %ERRORLEVEL% NEQ 0 (
    echo.
    echo [WRN] Standard installation failed. Likely missing C++ Build Tools for InsightFace.
    echo [INFO] Attempting to install pre-built InsightFace wheel for Python 3.11...
    
    pip install "https://github.com/Gourieff/Assets/raw/main/Insightface/insightface-0.7.3-cp311-cp311-win_amd64.whl"
    
    IF %ERRORLEVEL% NEQ 0 (
        echo.
        echo [ERROR] Failed to install InsightFace wheel.
        echo [TIP] Please install "Visual Studio Build Tools" with "Desktop development with C++".
        echo [LINK] https://visualstudio.microsoft.com/visual-cpp-build-tools/
        pause
        exit /b %ERRORLEVEL%
    )
    
    echo [INFO] InsightFace installed successfully. Retrying other requirements...
    pip install -r requirements.txt
    IF %ERRORLEVEL% NEQ 0 (
        echo [ERROR] Requirements installation failed even after InsightFace fix.
        pause
        exit /b %ERRORLEVEL%
    )
)

echo [INFO] checking setup...
python check_setup.py
IF %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Setup check failed.
    pause
    exit /b %ERRORLEVEL%
)

echo [INFO] Starting Face Attendance System...
echo [INFO] Open http://localhost:8000 in your browser.
echo [INFO] Press Ctrl+C to stop.

uvicorn app.main:app --host 0.0.0.0 --port 8000

pause
