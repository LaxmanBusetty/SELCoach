"""Admin endpoints for ingestion."""
import logging
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException

from api.schemas import IngestRequest, IngestResponse
from api.config import settings
from rag.ingestion.ingest_cli import ingest_directory

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.post("/ingest", response_model=IngestResponse)
async def ingest_documents(request: IngestRequest):
    """
    Ingest documents from a directory.
    
    Note: This endpoint should be restricted in production (e.g., localhost only).
    """
    if not settings.admin_enabled:
        raise HTTPException(
            status_code=403,
            detail="Admin endpoints are disabled. Set ADMIN_ENABLED=true to enable."
        )
    
    data_path = Path(request.path)
    if not data_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Path does not exist: {request.path}"
        )
    
    try:
        docs, chunks = await ingest_directory(
            data_path=data_path,
            default_grade=request.default_grade,
            default_casel=request.default_casel
        )
        
        return IngestResponse(
            status="success",
            documents_processed=docs,
            chunks_created=chunks,
            message=f"Processed {docs} documents, created {chunks} chunks"
        )
    except Exception as e:
        logger.error(f"Ingestion error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Ingestion failed: {str(e)}"
        )

