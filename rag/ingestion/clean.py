"""Text cleaning utilities."""
import re
import logging

logger = logging.getLogger(__name__)


def clean_text(text: str) -> str:
    """
    Clean and normalize text content.
    
    Args:
        text: Raw text content
        
    Returns:
        Cleaned text with normalized whitespace
    """
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove excessive newlines
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    return text


def extract_metadata(text: str) -> dict:
    """
    Extract basic metadata from text (title, publisher hints).
    
    Args:
        text: Text content
        
    Returns:
        Dictionary with extracted metadata
    """
    metadata = {}
    
    # Try to extract title from first heading
    title_match = re.search(r'^#\s+(.+)$', text, re.MULTILINE)
    if title_match:
        metadata['title'] = title_match.group(1).strip()
    
    # Look for publisher hints in text
    publisher_patterns = [
        r'published by\s+([A-Z][A-Za-z\s&]+)',
        r'©\s+([A-Z][A-Za-z\s&]+)',
    ]
    for pattern in publisher_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            metadata['publisher'] = match.group(1).strip()
            break
    
    return metadata

