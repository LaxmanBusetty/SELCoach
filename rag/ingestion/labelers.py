"""Labeling utilities for grade bands and CASEL competencies."""
import re
import logging
from typing import List, Optional

logger = logging.getLogger(__name__)

# CASEL 5 core competencies
CASEL_COMPETENCIES = [
    "Self-Awareness",
    "Self-Management",
    "Social Awareness",
    "Relationship Skills",
    "Responsible Decision-Making"
]

# Grade band patterns
GRADE_BAND_PATTERNS = {
    "K-2": [
        r'\b(kindergarten|k-2|k–2|pre-k|prek|preschool|early elementary)\b',
        r'\b(ages?\s*[0-5]|young children|toddlers)\b',
    ],
    "3-5": [
        r'\b(3-5|3–5|elementary|upper elementary|grades?\s*[3-5])\b',
        r'\b(ages?\s*[89]|age\s*1[01]|middle elementary)\b',
    ],
    "6-8": [
        r'\b(6-8|6–8|middle school|grades?\s*[6-8])\b',
        r'\b(ages?\s*1[1-4]|adolescent|tween)\b',
    ],
    "9-12": [
        r'\b(9-12|9–12|high school|secondary|grades?\s*[9]|grades?\s*1[0-2])\b',
        r'\b(ages?\s*1[4-9]|teenager|teen)\b',
    ],
}


def infer_grade_band(text: str, default: Optional[str] = None) -> str:
    """
    Infer grade band from text content.
    
    Args:
        text: Text content to analyze
        default: Default grade band if inference fails
        
    Returns:
        Grade band string: 'K-2', '3-5', '6-8', '9-12', or 'all'
    """
    text_lower = text.lower()
    
    # Check each grade band pattern
    matches = {}
    for band, patterns in GRADE_BAND_PATTERNS.items():
        count = 0
        for pattern in patterns:
            if re.search(pattern, text_lower, re.IGNORECASE):
                count += 1
        if count > 0:
            matches[band] = count
    
    if matches:
        # Return band with most matches
        return max(matches.items(), key=lambda x: x[1])[0]
    
    return default or "all"


def infer_casel_competencies(text: str, default: Optional[List[str]] = None) -> List[str]:
    """
    Infer CASEL competencies from text content.
    
    Args:
        text: Text content to analyze
        default: Default CASEL competencies if inference fails
        
    Returns:
        List of CASEL competency strings
    """
    text_lower = text.lower()
    found = []
    
    # Direct mentions
    for comp in CASEL_COMPETENCIES:
        comp_lower = comp.lower()
        # Check for full name or common variations
        patterns = [
            rf'\b{re.escape(comp_lower)}\b',
            rf'\b{re.escape(comp_lower.replace("-", " "))}\b',
        ]
        for pattern in patterns:
            if re.search(pattern, text_lower):
                found.append(comp)
                break
    
    # Keyword-based inference
    keyword_map = {
        "Self-Awareness": [
            "emotions", "feelings", "self-awareness", "identity", "strengths", "weaknesses",
            "self-reflection", "self-knowledge"
        ],
        "Self-Management": [
            "self-management", "self-control", "self-regulation", "coping", "stress",
            "anxiety", "impulse", "goal-setting", "organization", "time management"
        ],
        "Social Awareness": [
            "social awareness", "empathy", "perspective-taking", "diversity", "culture",
            "community", "social norms", "respect"
        ],
        "Relationship Skills": [
            "relationship", "communication", "cooperation", "teamwork", "conflict resolution",
            "friendship", "social skills", "listening", "assertiveness"
        ],
        "Responsible Decision-Making": [
            "decision-making", "problem-solving", "ethics", "consequences", "choices",
            "critical thinking", "evaluation", "judgment"
        ],
    }
    
    for comp, keywords in keyword_map.items():
        if comp in found:
            continue
        for keyword in keywords:
            if re.search(rf'\b{re.escape(keyword)}\b', text_lower):
                found.append(comp)
                break
    
    # Remove duplicates while preserving order
    seen = set()
    unique_found = []
    for comp in found:
        if comp not in seen:
            seen.add(comp)
            unique_found.append(comp)
    
    return unique_found if unique_found else (default or [])

