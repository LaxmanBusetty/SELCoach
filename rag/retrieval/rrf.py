"""Reciprocal Rank Fusion (RRF) implementation."""
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


def reciprocal_rank_fusion(
    result_sets: List[List[Dict[str, Any]]],
    k: int = 60,
    top_k: int = 10
) -> List[Dict[str, Any]]:
    """
    Fuse multiple ranked result sets using Reciprocal Rank Fusion.
    
    RRF score = Σ 1/(k + rank_i) for each result set
    
    Args:
        result_sets: List of ranked result lists (each result must have 'id' key)
        k: RRF constant (default 60)
        top_k: Number of top results to return
        
    Returns:
        Fused and re-ranked results with 'rrf_score' field
    """
    if not result_sets:
        return []
    
    # Build score map: doc_id -> RRF score
    scores: Dict[str, float] = {}
    doc_map: Dict[str, Dict[str, Any]] = {}
    
    for result_set in result_sets:
        for rank, result in enumerate(result_set, start=1):
            doc_id = str(result.get('id', ''))
            if not doc_id:
                continue
            
            # Calculate RRF contribution
            rrf_contribution = 1.0 / (k + rank)
            scores[doc_id] = scores.get(doc_id, 0.0) + rrf_contribution
            
            # Store document (prefer first occurrence for metadata)
            if doc_id not in doc_map:
                doc_map[doc_id] = result.copy()
    
    # Sort by RRF score descending
    sorted_docs = sorted(
        scores.items(),
        key=lambda x: x[1],
        reverse=True
    )[:top_k]
    
    # Build final results with RRF scores
    fused_results = []
    for doc_id, rrf_score in sorted_docs:
        doc = doc_map[doc_id].copy()
        doc['rrf_score'] = rrf_score
        fused_results.append(doc)
    
    logger.debug(f"RRF fused {len(fused_results)} results from {len(result_sets)} sets")
    return fused_results

