"""Chat endpoint router."""
import logging
from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime

from api.schemas import ChatRequest, ChatResponse, Citation, SafetyInfo, AnswerContent
from api.deps import get_db, get_embedding_client, get_llm_client
from api.config import settings
from rag.retrieval.hybrid import hybrid_search
from rag.generation.planner import plan_lesson
from rag.generation.generator import generate_lesson
from rag.safety.validator import validate_safety
from rag.retrieval.filters import normalize_grade_band, normalize_casel
import psycopg

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: psycopg.AsyncConnection = Depends(get_db),
    embed_client = Depends(get_embedding_client),
    llm_client = Depends(get_llm_client),
):
    """
    Generate a structured lesson plan from a query.
    
    Steps:
    1. Normalize context (grade_band, casel, duration)
    2. Hybrid retrieval (BM25 + vector with RRF)
    3. Planner → plan JSON
    4. Generator → lesson text
    5. Safety validator → label + patch if needed
    6. Build citations and why_this_answer
    7. Return ChatResponse
    """
    try:
        # 1. Normalize context
        context = request.context or {}
        grade_band = normalize_grade_band(context.get("grade_band")) or "all"
        casel = normalize_casel(context.get("casel"))
        duration_minutes = context.get("duration_minutes", 30)
        
        normalized_context = {
            "grade_band": grade_band,
            "casel": casel or [],
            "duration_minutes": duration_minutes
        }
        
        logger.info(f"Chat request: grade={grade_band}, casel={casel}, duration={duration_minutes}")
        
        # 2. Embed query
        query_embeddings = await embed_client.embed([request.query])
        query_embedding = query_embeddings[0]
        
        # 3. Hybrid retrieval
        retrieved = await hybrid_search(
            conn=db,
            query=request.query,
            query_embedding=query_embedding,
            grade_band=grade_band,
            casel_competencies=casel,
            top_k=10
        )
        
        if not retrieved:
            raise HTTPException(
                status_code=404,
                detail="No relevant content found. Please try a different query or ensure documents are ingested."
            )
        
        logger.info(f"Retrieved {len(retrieved)} chunks")
        
        # 4. Planner
        plan = await plan_lesson(
            query=request.query,
            retrieved_chunks=retrieved,
            context=normalized_context,
            llm_client=llm_client
        )
        
        # 5. Generator
        lesson_text = await generate_lesson(
            plan=plan,
            retrieved_chunks=retrieved,
            llm_client=llm_client
        )
        
        # 6. Safety validator
        safety_label, safety_notes, patched_content = await validate_safety(
            content=lesson_text,
            llm_client=llm_client,
            safety_mode=settings.safety_mode
        )
        
        if safety_label == "reject":
            raise HTTPException(
                status_code=400,
                detail="Content was rejected by safety validator. Please try a different query."
            )
        
        # 7. Build citations
        # Create source map from retrieved chunks
        source_map = {}
        for chunk in retrieved:
            source_id = chunk.get('source_id', 'unknown')
            if source_id not in source_map:
                source_map[source_id] = Citation(
                    source_id=source_id,
                    source_title=chunk.get('source_title'),
                    publisher=chunk.get('publisher'),
                    published_at=chunk.get('published_at'),
                    snippet=chunk.get('snippet')
                )
        
        citations = list(source_map.values())
        
        # 8. Build why_this_answer
        why_parts = [
            f"Retrieved {len(retrieved)} relevant chunks",
            f"Aligned to CASEL: {', '.join(plan.get('casel', []))}",
            f"Grade band: {plan.get('grade_band', 'all')}",
            f"Duration: {plan.get('duration_minutes', 30)} minutes"
        ]
        why_this_answer = ". ".join(why_parts) + "."
        
        # 9. Build response
        response = ChatResponse(
            role_routed="teacher",
            safety=SafetyInfo(
                label=safety_label,
                notes=safety_notes
            ),
            answer=AnswerContent(
                format="lesson_plan",
                content=patched_content,
                disclaimer="This is not medical or diagnostic advice."
            ),
            citations=citations,
            why_this_answer=why_this_answer
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

