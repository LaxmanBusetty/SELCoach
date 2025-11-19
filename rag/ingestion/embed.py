"""Embedding generation utilities."""
import logging
import hashlib
from typing import List

logger = logging.getLogger(__name__)


def compute_doc_hash(content: str, source_id: str) -> str:
    """
    Compute hash for document idempotency.
    
    Args:
        content: Document content
        source_id: Source identifier
        
    Returns:
        SHA256 hash string
    """
    combined = f"{source_id}:{content}"
    return hashlib.sha256(combined.encode("utf-8")).hexdigest()


async def generate_embeddings(
    texts: List[str],
    embed_client,
    batch_size: int = 100
) -> List[List[float]]:
    """
    Generate embeddings for a list of texts.
    
    Args:
        texts: List of text strings
        embed_client: Embedding client (from deps)
        batch_size: Batch size for API calls
        
    Returns:
        List of embedding vectors (1536-dim)
    """
    if not texts:
        return []
    
    all_embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        logger.info(f"Embedding batch {i//batch_size + 1}/{(len(texts)-1)//batch_size + 1}")
        embeddings = await embed_client.embed(batch, batch_size=len(batch))
        all_embeddings.extend(embeddings)
    
    logger.info(f"Generated {len(all_embeddings)} embeddings")
    return all_embeddings

