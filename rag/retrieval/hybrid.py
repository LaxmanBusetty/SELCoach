"""Hybrid retrieval combining lexical and vector search."""
import logging
from typing import List, Dict, Any, Optional

from rag.retrieval.store_pg import search_lexical, search_vector
from rag.retrieval.rrf import reciprocal_rank_fusion
from rag.retrieval.filters import normalize_grade_band, normalize_casel

logger = logging.getLogger(__name__)


async def hybrid_search(
    conn,
    query: str,
    query_embedding: List[float],
    grade_band: Optional[str] = None,
    casel_competencies: Optional[List[str]] = None,
    top_k: int = 10
) -> List[Dict[str, Any]]:
    """
    Perform hybrid search (BM25 + vector) with RRF fusion.
    Falls back to text search only if pgvector is not available.
    
    Args:
        conn: Database connection
        query: Text query
        query_embedding: Query embedding vector
        grade_band: Optional grade band filter
        casel_competencies: Optional CASEL competencies filter
        top_k: Number of top results to return
        
    Returns:
        List of fused results with metadata and evidence snippets
    """
    # Normalize filters
    grade_band = normalize_grade_band(grade_band)
    casel_competencies = normalize_casel(casel_competencies)
    
    # Perform lexical search
    lexical_results = await search_lexical(
        conn,
        query,
        grade_band=grade_band,
        casel_competencies=casel_competencies,
        limit=60
    )
    logger.info(f"Lexical search returned {len(lexical_results)} results")
    
    # Try vector search (may fail if pgvector not available)
    vector_results = []
    try:
        vector_results = await search_vector(
            conn,
            query_embedding,
            grade_band=grade_band,
            casel_competencies=casel_competencies,
            limit=60
        )
        logger.info(f"Vector search returned {len(vector_results)} results")
    except Exception as e:
        logger.warning(f"Vector search not available (pgvector may not be installed): {e}")
        logger.info("Falling back to text search only")
    
    # Fuse with RRF if we have both, otherwise use lexical only
    if vector_results:
        result_sets = [lexical_results, vector_results]
        fused = reciprocal_rank_fusion(result_sets, k=60, top_k=top_k)
    else:
        # Use lexical results only, take top_k
        fused = lexical_results[:top_k]
        # Add RRF score of 1.0 for consistency
        for result in fused:
            result['rrf_score'] = 1.0
    
    # Add evidence snippets (first few sentences of content)
    for result in fused:
        content = result.get('content', '')
        # Extract first 2-3 sentences as snippet
        sentences = content.split('. ')
        snippet = '. '.join(sentences[:3])
        if len(sentences) > 3:
            snippet += '.'
        result['snippet'] = snippet[:300]  # Limit snippet length
    
    return fused

