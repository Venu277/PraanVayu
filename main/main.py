"""PraanVayu main application entry point."""
import time
import logging
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from backend.api.city_routes import router as city_router
from backend.api.aqi_routes import router as aqi_router
from backend.api.risk_routes import router as risk_router
from backend.api.profile_routes import router as profile_router
from backend.api.plan_routes import router as plan_router
from backend.api.member_rules_routes import router as member_rules_router
from main.config import settings
from storage.database import init_db

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("praanvayu.main")

# Initialize database schema
init_db()

app = FastAPI(
    title="PraanVayu API",
    description="GenAI-powered Urban Air Quality Assistant",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start_time) * 1000.0
    logger.info(
        "%s %s -> status=%d duration=%.2fms",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms
    )
    return response

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled server exception at %s %s: %s", request.method, request.url.path, exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An internal server error occurred. Please try again later.",
            "error_type": exc.__class__.__name__
        }
    )

# Include API Routers
app.include_router(city_router)
app.include_router(aqi_router)
app.include_router(risk_router)
app.include_router(profile_router)
app.include_router(plan_router)
app.include_router(member_rules_router)

@app.get("/api/health", tags=["System"])
async def health_check():
    """Health check endpoint to verify service operational status."""
    return {
        "status": "ok",
        "service": "PraanVayu",
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0"
    }

@app.api_route("/{full_path:path}", methods=["GET"], include_in_schema=False)
async def debug_catch_all(request: Request, full_path: str):
    """Temporary debug route to identify what path Vercel sends."""
    return JSONResponse({
        "debug": True,
        "path_received": full_path,
        "request_url": str(request.url),
        "request_path": request.url.path,
        "frontend_path": str(settings.FRONTEND_DIR),
        "frontend_exists": settings.FRONTEND_DIR.exists()
    })

# Frontend routes & static files
frontend_path = settings.FRONTEND_DIR
logger.info("Frontend path: %s | exists: %s", frontend_path, frontend_path.exists())

@app.get("/dashboard", include_in_schema=False)
async def serve_dashboard():
    dashboard_file = frontend_path / "dashboard.html"
    if dashboard_file.exists():
        return FileResponse(dashboard_file)
    return JSONResponse(status_code=404, content={"detail": "dashboard.html not found"})

@app.get("/", include_in_schema=False)
async def serve_index():
    index_file = frontend_path / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return JSONResponse(status_code=200, content={"message": "PraanVayu API is running. Frontend not found at expected path.", "frontend_path": str(frontend_path)})

# Mount static assets only if the directory exists
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")
    app.mount("/", StaticFiles(directory=str(frontend_path), html=True), name="frontend")
