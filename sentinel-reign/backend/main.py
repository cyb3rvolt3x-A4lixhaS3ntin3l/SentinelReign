"""
SentinelReign Main Application
FastAPI backend for the technology intelligence platform
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from fastapi import FastAPI, Request, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime
import logging

from config.settings import settings
from backend.init_db import get_db, init_db
from backend.api import articles, categories, admin, crawler, ai_api, search

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(settings.logs_path / "sentinel.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="AI-driven Technology Intelligence Platform",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependency
def get_database():
    """Get database session"""
    db = next(get_db())
    try:
        yield db
    finally:
        db.close()


# Mount static files
try:
    app.mount("/static", StaticFiles(directory=str(project_root / "frontend")), name="static")
except Exception as e:
    logger.warning(f"Could not mount static files: {e}")


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    logger.info(f"Starting {settings.APP_NAME}...")
    
    # Initialize database
    try:
        init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
    
    logger.info(f"{settings.APP_NAME} started successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info(f"Shutting down {settings.APP_NAME}...")


@app.get("/", response_class=HTMLResponse, tags=["Frontend"])
async def root():
    """Serve the main frontend"""
    frontend_path = project_root / "frontend" / "index.html"
    if frontend_path.exists():
        return frontend_path.read_text()
    else:
        return HTMLResponse(
            content="<h1>SentinelReign API</h1><p>Visit /api/docs for API documentation</p>",
            status_code=200
        )


@app.get("/health", tags=["Health"])
async def health_check(db: Session = Depends(get_database)):
    """Health check endpoint"""
    try:
        # Check database connection
        db.execute("SELECT 1")
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "database": "connected",
            "version": "1.0.0"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Service unhealthy: {str(e)}"
        )


@app.get("/api/config", tags=["Configuration"])
async def get_public_config():
    """Get public configuration"""
    return {
        "app_name": settings.APP_NAME,
        "app_url": settings.APP_URL,
        "features": {
            "ai_generation": True,
            "crawler": settings.CRAWLER_ENABLED,
            "comments": False
        },
        "categories": [
            "News",
            "Cybersecurity",
            "Threat Intelligence",
            "Technology",
            "Science",
            "Electronics",
            "Tutorials",
            "Research"
        ]
    }


# Include routers
app.include_router(articles.router, prefix="/api/articles", tags=["Articles"])
app.include_router(categories.router, prefix="/api/categories", tags=["Categories"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin"])
app.include_router(crawler.router, prefix="/api/crawler", tags=["Crawler"])
app.include_router(ai_api.router, prefix="/api/ai", tags=["AI"])
app.include_router(search.router, prefix="/api/search", tags=["Search"])


if __name__ == "__main__":
    import uvicorn
    
    logger.info("Starting server with uvicorn...")
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.APP_DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
