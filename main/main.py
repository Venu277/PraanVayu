"""PraanVayu main application entry point."""
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from backend.api.city_routes import router as city_router
from backend.api.aqi_routes import router as aqi_router
from backend.api.risk_routes import router as risk_router
from backend.api.profile_routes import router as profile_router
from backend.api.plan_routes import router as plan_router
from main.config import settings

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

# Include routers
app.include_router(city_router)
app.include_router(aqi_router)
app.include_router(risk_router)
app.include_router(profile_router)
app.include_router(plan_router)

@app.get("/api/health", tags=["System"])
async def health_check():
    """Health check endpoint to verify service operational status."""
    return {
        "status": "ok",
        "service": "PraanVayu",
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0"
    }

# Mount static frontend directory if it exists
frontend_path = settings.FRONTEND_DIR
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")

    @app.get("/", include_in_schema=False)
    async def serve_index():
        index_file = frontend_path / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        return {"message": "PraanVayu Frontend placeholder. UI will be initialized in Step 7."}
