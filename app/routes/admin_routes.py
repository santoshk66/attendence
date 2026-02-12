from fastapi import APIRouter, Request, Form, Depends, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.db import get_db_connection, add_user, delete_user
from app.config import Config
from app.face_engine import face_engine
from app.camera import camera
import os
import cv2
import base64
import numpy as np
import pickle

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

# Simple Session Auth (Production should use standardized SessionMiddleware)
# For this task, we will check cookie manually or use a simple dependency.
# Since FastAPI doesn't built-in session easily without extensions, 
# we'll implement a basic dependency that checks a signed cookie.
from itsdangerous import URLSafeTimedSerializer
serializer = URLSafeTimedSerializer(Config.SECRET_KEY)

def get_current_user(request: Request):
    token = request.cookies.get("admin_session")
    if not token:
        return None
    try:
        data = serializer.loads(token, max_age=3600*24) # 24 hours
        return data.get("user")
    except:
        return None

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@router.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    if username == Config.ADMIN_USER and password == Config.ADMIN_PASS:
        response = RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
        token = serializer.dumps({"user": username})
        response.set_cookie("admin_session", token, httponly=True)
        return response
    return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials"})

@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/login")
    response.delete_cookie("admin_session")
    return response

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login")
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    total_users = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM logs WHERE date = DATE('now')")
    today_attendance = c.fetchone()[0]
    
    # Recent logs
    c.execute('''
        SELECT logs.timestamp, users.name, users.employee_id, logs.status, logs.confidence
        FROM logs 
        LEFT JOIN users ON logs.user_id = users.id 
        ORDER BY logs.timestamp DESC 
        LIMIT 10
    ''')
    recent_logs = c.fetchall()
    conn.close()
    
    return templates.TemplateResponse("dashboard.html", {
        "request": request, 
        "total_users": total_users,
        "today_attendance": today_attendance,
        "recent_logs": recent_logs
    })

@router.get("/users", response_class=HTMLResponse)
async def users_page(request: Request):
    if not get_current_user(request):
        return RedirectResponse("/login")
        
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
        SELECT u.id, u.employee_id, u.name, u.created_at, COUNT(DISTINCT e.id) as sample_count, MAX(l.timestamp) as last_seen
        FROM users u 
        LEFT JOIN embeddings e ON u.id = e.user_id 
        LEFT JOIN logs l ON u.id = l.user_id
        GROUP BY u.id
    ''')
    users = c.fetchall()
    conn.close()
    
    return templates.TemplateResponse("users.html", {"request": request, "users": users})

@router.post("/users/delete/{user_id}")
async def delete_user_route(user_id: int, request: Request):
    if not get_current_user(request):
        return RedirectResponse("/login")
    delete_user(user_id)
    face_engine.reload_embeddings() # Reload embeddings
    return RedirectResponse("/users", status_code=status.HTTP_303_SEE_OTHER)

@router.get("/users/add", response_class=HTMLResponse)
async def add_user_page(request: Request):
    if not get_current_user(request):
        return RedirectResponse("/login")
    return templates.TemplateResponse("add_user.html", {"request": request})

@router.post("/api/register_face")
async def register_face(request: Request):
    # This endpoint receives a JSON with 'name', 'employee_id' and 'images' (list of base64)
    # OR it processes the registration logic step-by-step.
    # New approach: Receiving a JSON with all data is safer but heavy.
    # Better: Client sends Name/ID -> created User in DB.
    # Then Client sends images one by one or in batch -> Backend adds embeddings.
    
    data = await request.json()
    name = data.get('name')
    emp_id = data.get('employee_id')
    images = data.get('images') # List of base64 strings
    
    if not name or not emp_id or not images:
        return {"success": False, "message": "Missing data"}
        
    # Check if user exists
    user_id = add_user(emp_id, name)
    if not user_id:
        return {"success": False, "message": "User ID already exists."}
        
    count = 0
    for img_b64 in images:
        if "," in img_b64:
            img_b64 = img_b64.split(",")[1]
        
        img_data = base64.b64decode(img_b64)
        np_arr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        
        # Detect and embed
        # Use face_engine.app.get() directly
        faces = face_engine.app.get(img)
        if len(faces) == 1:
            # Good sample
            emb = faces[0].embedding
            face_engine.add_embedding(user_id, emb)
            
            # Save image to disk for reference
            dirname = f"{emp_id}_{name}".replace(" ", "_")
            dirpath = os.path.join(Config.FACES_DIR, dirname)
            os.makedirs(dirpath, exist_ok=True)
            cv2.imwrite(os.path.join(dirpath, f"img_{count}.jpg"), img)
            count += 1
            
    if count == 0:
        # Failed to find faces in any image
        delete_user(user_id)
        return {"success": False, "message": "No faces detected in samples."}
        
    return {"success": True, "message": f"User added with {count} samples."}

@router.get("/logs", response_class=HTMLResponse)
async def logs_page(request: Request):
    if not get_current_user(request):
        return RedirectResponse("/login")
        
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
        SELECT logs.timestamp, users.name, users.employee_id, logs.status, logs.confidence, logs.camera_id
        FROM logs 
        LEFT JOIN users ON logs.user_id = users.id 
        ORDER BY logs.timestamp DESC 
        LIMIT 100
    ''')
    logs = c.fetchall()
    conn.close()
    return templates.TemplateResponse("logs.html", {"request": request, "logs": logs})

@router.get("/settings", response_class=HTMLResponse)
async def settings_page(request: Request):
    if not get_current_user(request):
        return RedirectResponse("/login")
    return templates.TemplateResponse("settings.html", {"request": request, "config": Config})
