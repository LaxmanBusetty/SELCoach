"""Tests for safety validator."""
import pytest
from unittest.mock import AsyncMock

from rag.safety.rules import check_rules, CAUTION_PREFIX
from rag.safety.validator import validate_safety


def test_check_rules_safe():
    """Test rule-based check for safe content."""
    safe_text = "This is a lesson about emotions and self-awareness for elementary students."
    label, notes = check_rules(safe_text)
    assert label == "safe"
    assert notes is None


def test_check_rules_needs_review():
    """Test rule-based check for content needing review."""
    review_text = "If a student discloses abuse, please contact the school counselor."
    label, notes = check_rules(review_text)
    assert label == "needs_review"
    assert notes is not None


def test_check_rules_reject():
    """Test rule-based check for rejected content."""
    reject_text = "This contains explicit sexual content involving minors."
    label, notes = check_rules(reject_text)
    assert label == "reject"
    assert "reject" in notes.lower()


@pytest.mark.asyncio
async def test_validate_safety_safe():
    """Test safety validation for safe content."""
    safe_content = "This is a standard SEL lesson about emotions."
    
    mock_llm = AsyncMock()
    mock_llm.chat_completion.return_value = '{"label": "safe", "reason": "Standard educational content"}'
    
    label, notes, patched = await validate_safety(safe_content, mock_llm, "fail-open")
    
    assert label == "safe"
    assert "This is not medical or diagnostic advice" in patched


@pytest.mark.asyncio
async def test_validate_safety_needs_review():
    """Test safety validation for content needing review."""
    review_content = "If a student mentions self-harm, contact the counselor."
    
    mock_llm = AsyncMock()
    mock_llm.chat_completion.return_value = '{"label": "needs_review", "reason": "Mentions self-harm"}'
    
    label, notes, patched = await validate_safety(review_content, mock_llm, "fail-open")
    
    assert label == "needs_review"
    assert CAUTION_PREFIX in patched or "⚠️" in patched


@pytest.mark.asyncio
async def test_validate_safety_fail_open():
    """Test fail-open mode when LLM check fails."""
    content = "Standard content"
    
    mock_llm = AsyncMock()
    mock_llm.chat_completion.side_effect = Exception("API error")
    
    # Should fall back to rule-based check
    label, notes, patched = await validate_safety(content, mock_llm, "fail-open")
    
    # Should still return a result (not reject)
    assert label in ["safe", "needs_review"]
    assert "This is not medical or diagnostic advice" in patched


@pytest.mark.asyncio
async def test_validate_safety_fail_closed():
    """Test fail-closed mode when LLM check fails."""
    content = "Standard content"
    
    mock_llm = AsyncMock()
    mock_llm.chat_completion.side_effect = Exception("API error")
    
    # Should reject on error
    label, notes, patched = await validate_safety(content, mock_llm, "fail-closed")
    
    assert label == "reject"

