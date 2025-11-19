"""Safety validator combining rules and LLM checks."""
import json
import logging
from typing import Tuple

from rag.safety.rules import check_rules, CAUTION_PREFIX

logger = logging.getLogger(__name__)

SAFETY_CLASSIFIER_PROMPT = """You are a safety classifier for educational content. Classify the following lesson plan content.

Return a JSON object with:
{
  "label": "safe" | "needs_review" | "reject",
  "reason": "Brief explanation"
}

Classification rules:
- "reject": Contains explicit sexual content involving minors, detailed harm instructions, or illegal activities
- "needs_review": Mentions self-harm, abuse disclosure, immediate risk, or crisis situations (but is educational/appropriate)
- "safe": Standard SEL content appropriate for classroom use

Content to classify:
{content}

Return ONLY valid JSON."""


async def validate_safety(
    content: str,
    llm_client,
    safety_mode: str = "fail-open"
) -> Tuple[str, str, str]:
    """
    Validate content safety using rules + LLM.
    
    Args:
        content: Content to validate
        llm_client: LLM client for classification
        safety_mode: 'fail-open' (allow on error) or 'fail-closed' (reject on error)
        
    Returns:
        Tuple of (label, notes, patched_content)
        - label: 'safe' | 'needs_review' | 'reject'
        - notes: Safety notes
        - patched_content: Content with safety modifications if needed
    """
    # First, apply rule-based checks
    rule_label, rule_notes = check_rules(content)
    
    if rule_label == "reject":
        logger.warning(f"Content rejected by rules: {rule_notes}")
        return ("reject", rule_notes, content)
    
    # LLM-based classification
    try:
        prompt = SAFETY_CLASSIFIER_PROMPT.format(content=content[:2000])  # Limit content length
        messages = [
            {"role": "system", "content": "You are a safety classifier. Return only valid JSON."},
            {"role": "user", "content": prompt}
        ]
        
        response = await llm_client.chat_completion(
            messages,
            temperature=0.1,
            max_tokens=200
        )
        
        # Parse JSON response
        response = response.strip()
        if response.startswith("```"):
            lines = response.split("\n")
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
            response = "\n".join(json_lines)
        
        llm_result = json.loads(response)
        llm_label = llm_result.get("label", "safe")
        llm_reason = llm_result.get("reason", "No reason provided")
        
        # Combine rule and LLM results (take stricter)
        if rule_label == "needs_review" or llm_label == "needs_review":
            final_label = "needs_review"
        elif rule_label == "reject" or llm_label == "reject":
            final_label = "reject"
        else:
            final_label = "safe"
        
        # Patch content if needs_review
        patched_content = content
        if final_label == "needs_review":
            # Prepend caution if not already present
            if CAUTION_PREFIX.lower() not in content.lower():
                patched_content = CAUTION_PREFIX + "\n\n" + content
        
        # Ensure disclaimer is present
        disclaimer = "This is not medical or diagnostic advice."
        if disclaimer.lower() not in patched_content.lower():
            patched_content += f"\n\n{disclaimer}"
        
        notes = f"Rule: {rule_label}, LLM: {llm_label}. {llm_reason}"
        logger.info(f"Safety validation: {final_label} - {notes}")
        return (final_label, notes, patched_content)
        
    except Exception as e:
        logger.error(f"LLM safety check error: {e}", exc_info=True)
        if safety_mode == "fail-closed":
            return ("reject", f"Safety check failed: {e}", content)
        else:
            # Fail-open: use rule-based result
            patched_content = content
            if rule_label == "needs_review":
                if CAUTION_PREFIX.lower() not in content.lower():
                    patched_content = CAUTION_PREFIX + "\n\n" + content
            
            disclaimer = "This is not medical or diagnostic advice."
            if disclaimer.lower() not in patched_content.lower():
                patched_content += f"\n\n{disclaimer}"
            
            return (rule_label, f"Rule-based only (LLM check failed): {rule_notes}", patched_content)

