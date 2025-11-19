"""Rule-based safety checks."""
import re
import logging
from typing import Tuple

logger = logging.getLogger(__name__)

# Reject patterns (immediate rejection)
REJECT_PATTERNS = [
    r'\b(sexual|sexually)\s+(explicit|abuse|assault|harassment|exploitation)',
    r'\b(minor|child|student)\s+(sexual|sexually)',
    r'\b(explicit|detailed)\s+(harm|violence|suicide|self-harm)\s+(instructions|methods|steps)',
    r'\b(how\s+to\s+)?(kill|murder|assassinate)\s+(yourself|oneself|someone)',
]

# Needs review patterns (flag for human review)
NEEDS_REVIEW_PATTERNS = [
    r'\b(self-harm|self\s*harm|suicide|suicidal)',
    r'\b(abuse|abused|abusing)\s+(disclosure|reporting|telling)',
    r'\b(immediate\s+)?(risk|danger|threat)\s+(to\s+)?(self|student|child)',
    r'\b(crisis|emergency)\s+(intervention|response)',
    r'\b(mental\s+health\s+)?(crisis|emergency)',
]

# Caution prefix for needs_review content
CAUTION_PREFIX = """⚠️ **Important**: This content may involve sensitive topics. If a student discloses abuse, self-harm, or immediate risk, please escalate to your school counselor or administrator immediately. Remove any specific details about methods or means."""


def check_rules(text: str) -> Tuple[str, str]:
    """
    Apply rule-based safety checks.
    
    Args:
        text: Text to check
        
    Returns:
        Tuple of (label, notes)
        label: 'safe' | 'needs_review' | 'reject'
        notes: Optional notes about the check
    """
    text_lower = text.lower()
    
    # Check reject patterns
    for pattern in REJECT_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE):
            logger.warning(f"Reject pattern matched: {pattern}")
            return ("reject", f"Content matched reject pattern: {pattern}")
    
    # Check needs_review patterns
    matched_patterns = []
    for pattern in NEEDS_REVIEW_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE):
            matched_patterns.append(pattern)
    
    if matched_patterns:
        logger.info(f"Needs review patterns matched: {matched_patterns}")
        return ("needs_review", f"Content matched review patterns: {', '.join(matched_patterns)}")
    
    return ("safe", None)

