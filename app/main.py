from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import os
from app.config import Config
from app.routes import admin_routes, api_routes

app = FastAPI(title="Face Attendance System")

# Mount Static Files
if not os.path.exists("static"):
    os.makedirs("static")
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include Routers
app.include_router(admin_routes.router)
app.include_router(api_routes.router)

@app.on_event("startup")
def startup_event():
    # Start camera and processor
    from app.camera import camera
    from app.processor import processor
    camera.start()
    processor.start()
    print("Application Startup: Camera and Processor started.")

@app.on_event("shutdown")
def shutdown_event():
    from app.camera import camera
    from app.processor import processor
    processor.stop()
    camera.stop()
    print("Application Shutdown: Camera and Processor stopped.")

@app.get("/")
def root():
    return RedirectResponse(url="/dashboard")
