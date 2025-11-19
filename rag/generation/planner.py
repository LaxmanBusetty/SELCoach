"""Lesson plan planner that creates structured outlines."""
import json
import logging
from typing import Dict, Any, List

from rag.generation.prompts_teacher import build_planner_prompt

logger = logging.getLogger(__name__)


async def plan_lesson(
    query: str,
    retrieved_chunks: List[Dict[str, Any]],
    context: Dict[str, Any],
    llm_client
) -> Dict[str, Any]:
    """
    Create a structured lesson plan outline.
    
    Args:
        query: User query
        retrieved_chunks: Retrieved document chunks
        context: Context dict with grade_band, casel, duration_minutes
        
    Returns:
        Plan dictionary with casel, grade_band, duration, outline, citations
    """
    # Build prompt
    prompt = build_planner_prompt(query, retrieved_chunks)
    
    # Get LLM response
    messages = [
        {"role": "system", "content": "You are a lesson plan planner. Return only valid JSON."},
        {"role": "user", "content": prompt}
    ]
    
    try:
        response_text = await llm_client.chat_completion(
            messages,
            temperature=0.3,
            max_tokens=1500
        )
        
        # Parse JSON (handle potential markdown code blocks)
        response_text = response_text.strip()
        if response_text.startswith("```"):
            # Extract JSON from code block
            lines = response_text.split("\n")
            json_lines = []
            in_json = False
            for line in lines:
                if line.strip().startswith("```"):
                    if not in_json:
                        in_json = True
                    else:
                        break
                elif in_json:
                    json_lines.append(line)
            response_text = "\n".join(json_lines)
        
        plan = json.loads(response_text)
        
        # Validate and set defaults
        if 'grade_band' not in plan:
            plan['grade_band'] = context.get('grade_band', 'all')
        if 'duration_minutes' not in plan:
            plan['duration_minutes'] = context.get('duration_minutes', 30)
        if 'casel' not in plan:
            plan['casel'] = context.get('casel', [])
        if 'outline' not in plan:
            plan['outline'] = {}
        if 'citations' not in plan:
            plan['citations'] = {}
        
        logger.info(f"Planned lesson: {plan['grade_band']}, {plan['duration_minutes']}min, CASEL: {plan['casel']}")
        return plan
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse planner JSON: {e}")
        logger.error(f"Response was: {response_text[:500]}")
        # Return fallback plan
        return {
            "casel": context.get('casel', []),
            "grade_band": context.get('grade_band', 'all'),
            "duration_minutes": context.get('duration_minutes', 30),
            "outline": {
                "Objective": "To be determined",
                "Activities": [],
                "Reflection": [],
                "Assessment": [],
                "Resources": []
            },
            "citations": {}
        }
    except Exception as e:
        logger.error(f"Planner error: {e}", exc_info=True)
        raise

