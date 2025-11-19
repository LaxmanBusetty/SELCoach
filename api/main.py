"""FastAPI application entry point."""
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import chat, admin
from api.config import settings

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Teacher SEL Coach API",
    description="RAG service for generating structured SEL lesson plans",
    version="0.1.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router)
app.include_router(admin.router)


@app.get("/healthz")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "teacher-sel-coach"}


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "service": "Teacher SEL Coach API",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/healthz"
    }

