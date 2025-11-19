"""Prompts for teacher lesson plan generation."""
from typing import List, Dict, Any

SYSTEM_PROMPT = """You are Teacher SEL Coach, an expert assistant that creates structured, classroom-ready Social-Emotional Learning (SEL) lesson plans.

Your task is to produce well-organized lesson plans with these five sections:
1. **Objective**: Clear learning objective aligned to CASEL competencies
2. **Activities**: Step-by-step activities with time allocations (e.g., "5 minutes: ...")
3. **Reflection**: Guided reflection questions for students
4. **Assessment**: Formative assessment strategies
5. **Resources**: Materials and references needed

Guidelines:
- Timebox all activities explicitly (e.g., "Opening (5 min): ...", "Main Activity (15 min): ...")
- Include differentiation notes when helpful (e.g., "For students who need support: ...")
- Cite sources using bracketed IDs like [src-001], [src-002] at the end of relevant bullets
- Align content to the specified CASEL competencies and grade band
- Use age-appropriate language and activities
- Avoid medical or diagnostic language
- Always end with: "This is not medical or diagnostic advice."

Format your response as a clear, structured lesson plan ready for classroom use."""


def build_planner_prompt(query: str, retrieved_chunks: List[Dict[str, Any]]) -> str:
    """
    Build prompt for lesson plan planner.
    
    Args:
        query: User query
        retrieved_chunks: Retrieved document chunks with metadata
        
    Returns:
        Planner prompt string
    """
    # Extract source information
    sources = []
    for i, chunk in enumerate(retrieved_chunks[:10], start=1):
        source_id = chunk.get('source_id', f'src-{i:03d}')
        source_title = chunk.get('source_title', 'Unknown')
        sources.append(f"[{source_id}] {source_title}")
    
    sources_text = "\n".join(sources)
    
    prompt = f"""Based on the user query and retrieved sources, create a structured lesson plan outline.

User Query: {query}

Available Sources:
{sources_text}

Create a JSON plan with this structure:
{{
  "casel": ["Self-Awareness", "Self-Management", ...],
  "grade_band": "3-5",
  "duration_minutes": 30,
  "outline": {{
    "Objective": "Clear learning objective",
    "Activities": [
      "Activity 1 with time allocation",
      "Activity 2 with time allocation"
    ],
    "Reflection": [
      "Reflection question 1",
      "Reflection question 2"
    ],
    "Assessment": [
      "Assessment strategy 1",
      "Assessment strategy 2"
    ],
    "Resources": [
      "Resource 1",
      "Resource 2"
    ]
  }},
  "citations": {{
    "Objective": ["src-001"],
    "Activities": ["src-001", "src-002"],
    "Reflection": ["src-002"],
    "Assessment": ["src-001"],
    "Resources": ["src-002"]
  }}
}}

Infer grade_band from query or context if not specified. Default to "all" if unclear.
Return ONLY valid JSON, no additional text."""
    
    return prompt


def build_generator_prompt(
    plan: Dict[str, Any],
    retrieved_chunks: List[Dict[str, Any]]
) -> str:
    """
    Build prompt for lesson plan generator.
    
    Args:
        plan: Lesson plan outline (from planner)
        retrieved_chunks: Retrieved document chunks
        
    Returns:
        Generator prompt string
    """
    # Build source reference map
    source_map = {}
    for chunk in retrieved_chunks[:10]:
        source_id = chunk.get('source_id', 'unknown')
        source_map[source_id] = {
            'title': chunk.get('source_title', 'Unknown'),
            'snippet': chunk.get('snippet', chunk.get('content', '')[:200])
        }
    
    import json
    plan_json = json.dumps(plan, indent=2)
    
    sources_text = "\n".join([
        f"[{sid}]: {info['title']}\n  {info['snippet'][:150]}..."
        for sid, info in source_map.items()
    ])
    
    prompt = f"""Generate a complete, classroom-ready lesson plan based on this outline:

{plan_json}

Source References:
{sources_text}

Requirements:
1. Expand the outline into a full lesson plan with all five sections
2. Include explicit time allocations for each activity (e.g., "Opening (5 minutes): ...")
3. Add differentiation notes where helpful (e.g., "For students who need additional support: ...")
4. Cite sources using bracketed IDs like [src-001] at the end of relevant content
5. Use age-appropriate language for grade band: {plan.get('grade_band', 'all')}
6. Align to CASEL competencies: {', '.join(plan.get('casel', []))}
7. End with: "This is not medical or diagnostic advice."

Format as a clear, structured lesson plan ready for immediate classroom use."""
    
    return prompt

