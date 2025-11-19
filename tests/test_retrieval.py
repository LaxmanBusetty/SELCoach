"""Tests for retrieval system."""
import pytest
import asyncio
import psycopg
from pathlib import Path

from rag.retrieval.filters import normalize_grade_band, normalize_casel
from rag.retrieval.rrf import reciprocal_rank_fusion
from rag.retrieval.store_pg import search_lexical, search_vector, upsert_document
from api.config import settings


@pytest.fixture
async def db_conn():
    """Create test database connection."""
    dsn = settings.db_dsn.replace("postgresql+psycopg://", "postgresql://")
    conn = await psycopg.AsyncConnection.connect(dsn)
    yield conn
    await conn.close()


@pytest.mark.asyncio
async def test_normalize_grade_band():
    """Test grade band normalization."""
    assert normalize_grade_band("k-2") == "K-2"
    assert normalize_grade_band("3-5") == "3-5"
    assert normalize_grade_band("6-8") == "6-8"
    assert normalize_grade_band("9-12") == "9-12"
    assert normalize_grade_band("all") == "all"
    assert normalize_grade_band(None) is None


@pytest.mark.asyncio
async def test_normalize_casel():
    """Test CASEL normalization."""
    casel = normalize_casel(["self-awareness", "Self-Management"])
    assert "Self-Awareness" in casel
    assert "Self-Management" in casel
    
    casel = normalize_casel(["invalid", "Self-Awareness"])
    assert "Self-Awareness" in casel
    assert len(casel) == 1


@pytest.mark.asyncio
async def test_rrf_fusion():
    """Test Reciprocal Rank Fusion."""
    # Create mock result sets
    set1 = [
        {"id": "doc1", "content": "content1"},
        {"id": "doc2", "content": "content2"},
        {"id": "doc3", "content": "content3"},
    ]
    set2 = [
        {"id": "doc2", "content": "content2"},
        {"id": "doc1", "content": "content1"},
        {"id": "doc4", "content": "content4"},
    ]
    
    fused = reciprocal_rank_fusion([set1, set2], k=60, top_k=3)
    
    assert len(fused) == 3
    assert all("rrf_score" in doc for doc in fused)
    # doc2 should rank highest (appears in both sets, high ranks)
    assert fused[0]["id"] in ["doc1", "doc2"]


@pytest.mark.asyncio
async def test_upsert_document(db_conn):
    """Test document upsert."""
    import uuid
    
    doc_id = await upsert_document(
        conn=db_conn,
        source_id="test-source-1",
        source_title="Test Document",
        publisher="Test Publisher",
        published_at=None,
        grade_band="3-5",
        casel_competencies=["Self-Awareness"],
        tags=[],
        content="This is test content for SEL lesson.",
        embedding=[0.1] * 1536,  # Dummy embedding
        doc_hash="test-hash-123"
    )
    
    assert isinstance(doc_id, uuid.UUID)
    
    # Test idempotency (same hash should update, not create new)
    doc_id2 = await upsert_document(
        conn=db_conn,
        source_id="test-source-1-updated",
        source_title="Test Document Updated",
        publisher="Test Publisher",
        published_at=None,
        grade_band="3-5",
        casel_competencies=["Self-Awareness", "Self-Management"],
        tags=[],
        content="This is updated test content.",
        embedding=[0.2] * 1536,
        doc_hash="test-hash-123"  # Same hash
    )
    
    # Should return same ID (update, not insert)
    assert doc_id == doc_id2


@pytest.mark.asyncio
async def test_search_lexical(db_conn):
    """Test lexical search."""
    # First, insert a test document
    await upsert_document(
        conn=db_conn,
        source_id="test-lexical-1",
        source_title="Test Lexical Document",
        publisher=None,
        published_at=None,
        grade_band="3-5",
        casel_competencies=["Self-Awareness"],
        tags=[],
        content="This document contains information about emotions and feelings for elementary students.",
        embedding=[0.1] * 1536,
        doc_hash="test-lexical-hash-1"
    )
    
    # Search for "emotions"
    results = await search_lexical(
        conn=db_conn,
        query="emotions",
        grade_band="3-5",
        limit=10
    )
    
    assert len(results) > 0
    assert any("emotions" in r.get("content", "").lower() for r in results)


@pytest.mark.asyncio
async def test_search_vector(db_conn):
    """Test vector search."""
    # Insert test document
    test_embedding = [0.1] * 1536
    await upsert_document(
        conn=db_conn,
        source_id="test-vector-1",
        source_title="Test Vector Document",
        publisher=None,
        published_at=None,
        grade_band="3-5",
        casel_competencies=["Self-Management"],
        tags=[],
        content="Test content about managing anxiety and stress.",
        embedding=test_embedding,
        doc_hash="test-vector-hash-1"
    )
    
    # Search with similar embedding
    query_embedding = [0.11] * 1536  # Slightly different
    results = await search_vector(
        conn=db_conn,
        query_embedding=query_embedding,
        grade_band="3-5",
        limit=10
    )
    
    assert len(results) > 0
    assert all("similarity" in r for r in results)

