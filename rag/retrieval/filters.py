"""Filter normalization utilities."""
from typing import Optional, List


def normalize_grade_band(grade_band: Optional[str]) -> Optional[str]:
    """
    Normalize grade band input.
    
    Args:
        grade_band: Grade band string
        
    Returns:
        Normalized grade band: 'K-2', '3-5', '6-8', '9-12', or 'all'
    """
    if not grade_band:
        return None
    
    grade_band = grade_band.strip()
    
    # Normalize common variations
    normalized = {
        "k-2": "K-2",
        "k–2": "K-2",
        "3-5": "3-5",
        "3–5": "3-5",
        "6-8": "6-8",
        "6–8": "6-8",
        "9-12": "9-12",
        "9–12": "9-12",
        "all": "all",
    }
    
    return normalized.get(grade_band.lower(), grade_band)


def normalize_casel(casel: Optional[List[str]]) -> Optional[List[str]]:
    """
    Normalize CASEL competency list.
    
    Args:
        casel: List of CASEL competency strings
        
    Returns:
        Normalized list with valid CASEL competencies
    """
    if not casel:
        return None
    
    valid_competencies = {
        "Self-Awareness",
        "Self-Management",
        "Social Awareness",
        "Relationship Skills",
        "Responsible Decision-Making"
    }
    
    normalized = []
    for comp in casel:
        comp_clean = comp.strip()
        # Try exact match first
        if comp_clean in valid_competencies:
            normalized.append(comp_clean)
        else:
            # Try case-insensitive match
            for valid in valid_competencies:
                if comp_clean.lower() == valid.lower():
                    normalized.append(valid)
                    break
    
    return normalized if normalized else None

