"""Lesson plan generator that creates final lesson text."""
import logging
from typing import Dict, Any, List

from rag.generation.prompts_teacher import SYSTEM_PROMPT, build_generator_prompt

logger = logging.getLogger(__name__)


async def generate_lesson(
    plan: Dict[str, Any],
    retrieved_chunks: List[Dict[str, Any]],
    llm_client
) -> str:
    """
    Generate final lesson plan text from outline.
    
    Args:
        plan: Lesson plan outline (from planner)
        retrieved_chunks: Retrieved document chunks
        
    Returns:
        Complete lesson plan text
    """
    # Build prompt
    prompt = build_generator_prompt(plan, retrieved_chunks)
    
    # Get LLM response
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt}
    ]
    
    try:
        lesson_text = await llm_client.chat_completion(
            messages,
            temperature=0.7,
            max_tokens=2500
        )
        
        # Ensure disclaimer is present
        disclaimer = "This is not medical or diagnostic advice."
        if disclaimer.lower() not in lesson_text.lower():
            lesson_text += f"\n\n{disclaimer}"
        
        logger.info(f"Generated lesson plan ({len(lesson_text)} chars)")
        return lesson_text
        
    except Exception as e:
        logger.error(f"Generator error: {e}", exc_info=True)
        raise

