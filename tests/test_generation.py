"""Tests for generation system."""
import pytest
import json
from unittest.mock import AsyncMock

from rag.generation.planner import plan_lesson
from rag.generation.generator import generate_lesson
from rag.generation.prompts_teacher import build_planner_prompt, build_generator_prompt


def test_build_planner_prompt():
    """Test planner prompt construction."""
    query = "Create a lesson on emotions"
    chunks = [
        {"source_id": "src-001", "source_title": "Test Source 1"},
        {"source_id": "src-002", "source_title": "Test Source 2"},
    ]
    
    prompt = build_planner_prompt(query, chunks)
    
    assert query in prompt
    assert "src-001" in prompt
    assert "src-002" in prompt
    assert "JSON" in prompt


def test_build_generator_prompt():
    """Test generator prompt construction."""
    plan = {
        "casel": ["Self-Awareness"],
        "grade_band": "3-5",
        "duration_minutes": 30,
        "outline": {
            "Objective": "Test objective",
            "Activities": ["Activity 1"],
            "Reflection": ["Question 1"],
            "Assessment": ["Assessment 1"],
            "Resources": ["Resource 1"],
        },
        "citations": {}
    }
    
    chunks = [
        {"source_id": "src-001", "source_title": "Test", "snippet": "Test snippet"},
    ]
    
    prompt = build_generator_prompt(plan, chunks)
    
    assert "3-5" in prompt
    assert "Self-Awareness" in prompt
    assert "src-001" in prompt


@pytest.mark.asyncio
async def test_plan_lesson():
    """Test lesson planning."""
    query = "Create a lesson on emotions for 3rd grade"
    chunks = [
        {"source_id": "src-001", "source_title": "Emotions Guide"},
    ]
    context = {
        "grade_band": "3-5",
        "casel": ["Self-Awareness"],
        "duration_minutes": 30
    }
    
    # Mock LLM client
    mock_llm = AsyncMock()
    mock_plan = {
        "casel": ["Self-Awareness"],
        "grade_band": "3-5",
        "duration_minutes": 30,
        "outline": {
            "Objective": "Students will identify emotions",
            "Activities": ["Activity 1"],
            "Reflection": ["Question 1"],
            "Assessment": ["Assessment 1"],
            "Resources": ["Resource 1"],
        },
        "citations": {}
    }
    mock_llm.chat_completion.return_value = json.dumps(mock_plan)
    
    plan = await plan_lesson(query, chunks, context, mock_llm)
    
    assert plan["grade_band"] == "3-5"
    assert plan["duration_minutes"] == 30
    assert "outline" in plan
    assert "casel" in plan


@pytest.mark.asyncio
async def test_generate_lesson():
    """Test lesson generation."""
    plan = {
        "casel": ["Self-Awareness"],
        "grade_band": "3-5",
        "duration_minutes": 30,
        "outline": {
            "Objective": "Test objective",
            "Activities": ["Activity 1"],
            "Reflection": ["Question 1"],
            "Assessment": ["Assessment 1"],
            "Resources": ["Resource 1"],
        },
        "citations": {}
    }
    
    chunks = [
        {"source_id": "src-001", "source_title": "Test", "snippet": "Test snippet"},
    ]
    
    # Mock LLM client
    mock_llm = AsyncMock()
    mock_lesson = """# Lesson Plan

## Objective
Test objective

## Activities
Activity 1 (5 minutes)

## Reflection
Question 1

## Assessment
Assessment 1

## Resources
Resource 1

This is not medical or diagnostic advice."""
    mock_llm.chat_completion.return_value = mock_lesson
    
    lesson = await generate_lesson(plan, chunks, mock_llm)
    
    assert "Objective" in lesson or "objective" in lesson.lower()
    assert "This is not medical or diagnostic advice" in lesson

