"""SAM3 Video Labeling Tool - FastAPI Main Application."""
from contextlib import asynccontextmanager

from api import track as track_api
from api import video as video_api
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
from services import session_manager
from utils.config import settings

logger.add(
    "log/app.log",  # 日志文件路径
    rotation="500 MB",  # 按大小轮转（500MB一个文件）
    retention="30 days",  # 保留30天日志
    compression="zip",  # 压缩过期日志
    level="INFO",  # 只记录INFO及以上级别
    encoding="utf-8",  # 编码
    enqueue=True,  # 异步写入（多进程/线程安全）
)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Application lifespan manager for startup and shutdown."""
    # Startup
    logger.info("Starting SAM3 Label Tool Backend...")
    logger.info(f"Session TTL: {settings.session_ttl}s, Max Sessions: {settings.max_sessions}")
    logger.info("API routers initialized")

    # Start background session cleanup task
    session_manager.start_background_cleanup()
    logger.info("Session cleanup task started")

    yield

    # Shutdown
    logger.info("Shutting down SAM3 Label Tool Backend...")
    session_manager.stop_background_cleanup()
    logger.info("Shutdown complete")


app = FastAPI(
    title="Video Track Labeling Tool",
    description="Backend API for SAM3-based video object segmentation and labeling",
    version="0.1.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,  # ty:ignore[invalid-argument-type]
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
try:
    logger.info(f"Track API routes: {[route.path for route in track_api.router.routes]}")
    app.include_router(track_api.router)
    logger.info(f"Video API routes: {[route.path for route in video_api.router.routes]}")
    app.include_router(video_api.router)
except Exception as e:
    logger.error(f"Failed to include track/video routers: {e}")
    import traceback
    traceback.print_exc()


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "SAM3 Video Labeling Tool API",
        "version": "0.1.0",
        "status": "running",
        "endpoints": {
            "track": "/api/track",
            "video": "/api/video",
        }
    }


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy"
    }


# Session status endpoints
@app.get("/api/session/status")
async def session_status():
    """
    Get current session status including counts and limit information.

    Returns session counts by type and whether the limit is exceeded.
    """
    counts = session_manager.get_session_count()
    return {
        "track_sessions": counts["track"],
        "video_sessions": counts["video"],
        "total_sessions": counts["total"],
        "max_sessions": settings.max_sessions,
        "limit_exceeded": session_manager.is_session_limit_exceeded(),
        "session_ttl_seconds": settings.session_ttl
    }


@app.get("/api/session/can-create")
async def can_create_session():
    """
    Check if a new session can be created.

    Returns whether the session limit has been reached.
    """
    exceeded = session_manager.is_session_limit_exceeded()
    return {
        "can_create": not exceeded,
        "limit_exceeded": exceeded,
        "max_sessions": settings.max_sessions,
        "current_sessions": session_manager.get_session_count()["total"]
    }


# Exception handlers
@app.exception_handler(KeyError)
async def key_error_handler(_jrequest, exc):
    """Handle KeyError (session not found)."""
    return JSONResponse(
        status_code=404,
        content={"error": "Session not found", "detail": str(exc)}
    )


@app.exception_handler(ValueError)
async def value_error_handler(_request, exc):
    """Handle ValueError (invalid input)."""
    return JSONResponse(
        status_code=400,
        content={"error": "Invalid input", "detail": str(exc)}
    )


@app.exception_handler(Exception)
async def general_exception_handler(_request, exc):
    """Handle general exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)}
    )


if __name__ == "__main__":
    import uvicorn

    # Use new 'port' setting, fallback to legacy 'api_port' for backwards compatibility
    port = settings.port if settings.api_port is None else settings.api_port

    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=port,
        reload=True,
        log_level="info"
    )
