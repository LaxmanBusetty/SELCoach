"""PostgreSQL storage utilities for documents."""
import logging
import uuid
from typing import List, Dict, Any, Optional
import psycopg
from psycopg.rows import dict_row

logger = logging.getLogger(__name__)


async def upsert_document(
    conn: psycopg.AsyncConnection,
    source_id: str,
    source_title: Optional[str],
    publisher: Optional[str],
    published_at: Optional[str],
    grade_band: str,
    casel_competencies: List[str],
    tags: List[str],
    content: str,
    embedding: List[float],
    doc_hash: str
) -> uuid.UUID:
    """
    Upsert a document chunk into the database.
    Embedding is optional if pgvector is not available.
    
    Args:
        conn: Database connection
        source_id: Source identifier
        source_title: Source title
        publisher: Publisher name
        published_at: Publication date (ISO format string)
        grade_band: Grade band
        casel_competencies: List of CASEL competencies
        tags: Additional tags
        content: Document content
        embedding: Embedding vector (1536-dim) - optional
        doc_hash: Document hash for idempotency
        
    Returns:
        Document UUID
    """
    # Check if vector extension is available
    try:
        async with conn.cursor() as check_cur:
            await check_cur.execute(
                "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector')"
            )
            has_vector = (await check_cur.fetchone())[0]
    except Exception:
        has_vector = False
    
    # Convert embedding to PostgreSQL vector format if available
    embedding_str = None
    if has_vector and embedding:
        embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"
    
    async with conn.cursor() as cur:
        # Check if document exists by hash
        await cur.execute(
            "SELECT id FROM documents WHERE doc_hash = %s",
            (doc_hash,)
        )
        existing = await cur.fetchone()
        
        if existing:
            doc_id = existing[0]
            # Update existing document
            if embedding_str:
                await cur.execute(
                    """
                    UPDATE documents
                    SET source_id = %s,
                        source_title = %s,
                        publisher = %s,
                        published_at = %s::timestamptz,
                        grade_band = %s,
                        casel_competencies = %s,
                        tags = %s,
                        content = %s,
                        content_tsv = to_tsvector('english', %s),
                        embedding = %s::vector
                    WHERE doc_hash = %s
                    """,
                    (
                        source_id,
                        source_title,
                        publisher,
                        published_at,
                        grade_band,
                        casel_competencies,
                        tags,
                        content,
                        content,
                        embedding_str,
                        doc_hash,
                    )
                )
            else:
                await cur.execute(
                    """
                    UPDATE documents
                    SET source_id = %s,
                        source_title = %s,
                        publisher = %s,
                        published_at = %s::timestamptz,
                        grade_band = %s,
                        casel_competencies = %s,
                        tags = %s,
                        content = %s,
                        content_tsv = to_tsvector('english', %s)
                    WHERE doc_hash = %s
                    """,
                    (
                        source_id,
                        source_title,
                        publisher,
                        published_at,
                        grade_band,
                        casel_competencies,
                        tags,
                        content,
                        content,
                        doc_hash,
                    )
                )
            logger.debug(f"Updated document {doc_id} (hash: {doc_hash[:8]}...)")
        else:
            # Insert new document
            doc_id = uuid.uuid4()
            if embedding_str:
                await cur.execute(
                    """
                    INSERT INTO documents (
                        id, source_id, source_title, publisher, published_at,
                        grade_band, casel_competencies, tags, content,
                        content_tsv, embedding, doc_hash
                    ) VALUES (
                        %s, %s, %s, %s, %s::timestamptz,
                        %s, %s, %s, %s,
                        to_tsvector('english', %s), %s::vector, %s
                    )
                    """,
                    (
                        doc_id,
                        source_id,
                        source_title,
                        publisher,
                        published_at,
                        grade_band,
                        casel_competencies,
                        tags,
                        content,
                        content,
                        embedding_str,
                        doc_hash,
                    )
                )
            else:
                await cur.execute(
                    """
                    INSERT INTO documents (
                        id, source_id, source_title, publisher, published_at,
                        grade_band, casel_competencies, tags, content,
                        content_tsv, doc_hash
                    ) VALUES (
                        %s, %s, %s, %s, %s::timestamptz,
                        %s, %s, %s, %s,
                        to_tsvector('english', %s), %s
                    )
                    """,
                    (
                        doc_id,
                        source_id,
                        source_title,
                        publisher,
                        published_at,
                        grade_band,
                        casel_competencies,
                        tags,
                        content,
                        content,
                        doc_hash,
                    )
                )
            logger.debug(f"Inserted document {doc_id} (hash: {doc_hash[:8]}...)")
        
        await conn.commit()
        return doc_id


async def search_lexical(
    conn: psycopg.AsyncConnection,
    query: str,
    grade_band: Optional[str] = None,
    casel_competencies: Optional[List[str]] = None,
    limit: int = 60
) -> List[Dict[str, Any]]:
    """
    Perform lexical (BM25) search using tsvector.
    Falls back to simple text search if tsvector search returns no results.
    
    Args:
        conn: Database connection
        query: Search query
        grade_band: Optional grade band filter
        casel_competencies: Optional CASEL competencies filter
        limit: Maximum number of results
        
    Returns:
        List of document dictionaries with rank
    """
    conditions = ["content_tsv @@ plainto_tsquery('english', %s)"]
    params = [query]
    
    if grade_band:
        if grade_band == "all":
            # No filter
            pass
        else:
            conditions.append("(grade_band = %s OR grade_band = 'all')")
            params.append(grade_band)
    
    if casel_competencies:
        conditions.append("casel_competencies && %s")
        params.append(casel_competencies)
    
    where_clause = " AND ".join(conditions)
    
    sql = f"""
        SELECT 
            id,
            source_id,
            source_title,
            publisher,
            published_at,
            grade_band,
            casel_competencies,
            content,
            ts_rank(content_tsv, plainto_tsquery('english', %s)) as rank
        FROM documents
        WHERE {where_clause}
        ORDER BY rank DESC
        LIMIT %s
    """
    params.append(query)  # Add query again for ts_rank
    params.append(limit)
    
    async with conn.cursor() as cur:
        await cur.execute(sql, params)
        results = await cur.fetchall()
        results_list = [dict(row) for row in results]
        
        # If no results, try without filters first, then with fallback text search
        if not results_list:
            logger.warning(f"tsvector search with filters returned no results for '{query}', trying without filters")
            # Try without grade_band and CASEL filters
            simple_conditions = ["content_tsv @@ plainto_tsquery('english', %s)"]
            simple_params = [query, query, limit]
            simple_sql = """
                SELECT 
                    id,
                    source_id,
                    source_title,
                    publisher,
                    published_at,
                    grade_band,
                    casel_competencies,
                    content,
                    ts_rank(content_tsv, plainto_tsquery('english', %s)) as rank
                FROM documents
                WHERE content_tsv @@ plainto_tsquery('english', %s)
                ORDER BY rank DESC
                LIMIT %s
            """
            await cur.execute(simple_sql, simple_params)
            simple_results = await cur.fetchall()
            results_list = [dict(row) for row in simple_results]
            logger.info(f"Search without filters returned {len(results_list)} results")
        
        # If still no results, try simple text search as final fallback
        if not results_list:
            logger.warning(f"tsvector search returned no results for '{query}', trying fallback text search")
            fallback_conditions = ["LOWER(content) LIKE LOWER(%s)"]
            fallback_params = [f"%{query}%"]
            
            if grade_band:
                if grade_band != "all":
                    fallback_conditions.append("(grade_band = %s OR grade_band = 'all')")
                    fallback_params.append(grade_band)
            
            if casel_competencies:
                fallback_conditions.append("casel_competencies && %s")
                fallback_params.append(casel_competencies)
            
            fallback_where = " AND ".join(fallback_conditions)
            fallback_sql = f"""
                SELECT 
                    id,
                    source_id,
                    source_title,
                    publisher,
                    published_at,
                    grade_band,
                    casel_competencies,
                    content,
                    1.0 as rank
                FROM documents
                WHERE {fallback_where}
                LIMIT %s
            """
            fallback_params.append(limit)
            
            await cur.execute(fallback_sql, fallback_params)
            fallback_results = await cur.fetchall()
            results_list = [dict(row) for row in fallback_results]
            logger.info(f"Fallback search returned {len(results_list)} results")
        
        return results_list


async def search_vector(
    conn: psycopg.AsyncConnection,
    query_embedding: List[float],
    grade_band: Optional[str] = None,
    casel_competencies: Optional[List[str]] = None,
    limit: int = 60
) -> List[Dict[str, Any]]:
    """
    Perform vector similarity search.
    Returns empty list if pgvector is not available.
    
    Args:
        conn: Database connection
        query_embedding: Query embedding vector
        grade_band: Optional grade band filter
        casel_competencies: Optional CASEL competencies filter
        limit: Maximum number of results
        
    Returns:
        List of document dictionaries with similarity score
    """
    # Check if vector extension is available
    try:
        async with conn.cursor() as check_cur:
            await check_cur.execute(
                "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector')"
            )
            has_vector = (await check_cur.fetchone())[0]
            if not has_vector:
                logger.warning("pgvector extension not found, skipping vector search")
                return []
    except Exception as e:
        logger.warning(f"Could not check for vector extension: {e}")
        return []
    
    embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"
    
    conditions = []
    params = [embedding_str]
    
    if grade_band:
        if grade_band == "all":
            # No filter
            pass
        else:
            conditions.append("(grade_band = %s OR grade_band = 'all')")
            params.append(grade_band)
    
    if casel_competencies:
        conditions.append("casel_competencies && %s")
        params.append(casel_competencies)
    
    # Add check for embedding column existence
    conditions.append("embedding IS NOT NULL")
    
    where_clause = " AND ".join(conditions) if conditions else "1=1"
    
    sql = f"""
        SELECT 
            id,
            source_id,
            source_title,
            publisher,
            published_at,
            grade_band,
            casel_competencies,
            content,
            1 - (embedding <=> %s::vector) as similarity
        FROM documents
        WHERE {where_clause}
        ORDER BY embedding <=> %s::vector
        LIMIT %s
    """
    params.append(embedding_str)
    params.append(embedding_str)
    params.append(limit)
    
    try:
        async with conn.cursor() as cur:
            await cur.execute(sql, params)
            results = await cur.fetchall()
            return [dict(row) for row in results]
    except Exception as e:
        logger.warning(f"Vector search failed: {e}")
        return []

