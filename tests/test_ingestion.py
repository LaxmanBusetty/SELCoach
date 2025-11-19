"""Tests for ingestion pipeline."""
import pytest
from pathlib import Path

from rag.ingestion.loaders import load_markdown_files
from rag.ingestion.clean import clean_text, extract_metadata
from rag.ingestion.chunk import chunk_text, estimate_tokens
from rag.ingestion.labelers import infer_grade_band, infer_casel_competencies
from rag.ingestion.embed import compute_doc_hash


def test_load_markdown_files():
    """Test loading markdown files."""
    data_dir = Path("data/teacher")
    files = load_markdown_files(data_dir)
    assert len(files) >= 2  # Should have at least seed files
    assert all(isinstance(f, tuple) and len(f) == 2 for f in files)


def test_clean_text():
    """Test text cleaning."""
    dirty = "This   has   multiple   spaces\n\n\nAnd   newlines"
    clean = clean_text(dirty)
    assert "   " not in clean
    assert "\n\n\n" not in clean
    assert clean.strip() == clean


def test_extract_metadata():
    """Test metadata extraction."""
    text = "# Test Title\n\nSome content published by Test Publisher"
    metadata = extract_metadata(text)
    assert metadata.get('title') == "Test Title"
    assert metadata.get('publisher') is not None


def test_chunk_text():
    """Test text chunking."""
    text = "This is a test. " * 100  # Create longer text
    chunks = chunk_text(text, target_tokens=50, overlap_tokens=10)
    assert len(chunks) > 0
    # Check chunk sizes are reasonable
    for chunk in chunks:
        tokens = estimate_tokens(chunk)
        assert tokens <= 100  # Allow some flexibility


def test_chunk_sizes():
    """Test that chunks are appropriately sized."""
    text = """
    # Heading 1
    
    Paragraph one with some content.
    
    # Heading 2
    
    Paragraph two with more content.
    """ * 20  # Make it longer
    
    chunks = chunk_text(text, target_tokens=350, overlap_tokens=50)
    assert len(chunks) > 0
    
    # Most chunks should be close to target (allow 2x for flexibility)
    token_counts = [estimate_tokens(c) for c in chunks]
    avg_tokens = sum(token_counts) / len(token_counts) if token_counts else 0
    assert 100 <= avg_tokens <= 700  # Reasonable range


def test_infer_grade_band():
    """Test grade band inference."""
    # Test explicit mentions
    assert infer_grade_band("This is for grades 3-5") == "3-5"
    assert infer_grade_band("Middle school students") == "6-8"
    assert infer_grade_band("High school curriculum") == "9-12"
    assert infer_grade_band("Kindergarten activities") == "K-2"
    
    # Test default
    assert infer_grade_band("Generic content", default="all") == "all"


def test_infer_casel():
    """Test CASEL competency inference."""
    # Test direct mentions
    text = "This lesson focuses on Self-Awareness and Self-Management"
    casel = infer_casel_competencies(text)
    assert "Self-Awareness" in casel
    assert "Self-Management" in casel
    
    # Test keyword-based
    text = "Students will learn about emotions and coping strategies"
    casel = infer_casel_competencies(text)
    assert len(casel) > 0


def test_compute_doc_hash():
    """Test document hash computation."""
    hash1 = compute_doc_hash("content", "source1")
    hash2 = compute_doc_hash("content", "source1")
    hash3 = compute_doc_hash("different", "source1")
    
    assert hash1 == hash2  # Same content, same hash
    assert hash1 != hash3  # Different content, different hash


def test_hash_idempotency():
    """Test that same content produces same hash."""
    content = "Test content for idempotency"
    source = "test-source"
    
    hash1 = compute_doc_hash(content, source)
    hash2 = compute_doc_hash(content, source)
    
    assert hash1 == hash2

