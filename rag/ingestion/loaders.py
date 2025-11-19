"""Document loaders for various file formats."""
import logging
from pathlib import Path
from typing import List, Tuple

logger = logging.getLogger(__name__)


def load_markdown_files(data_dir: Path) -> List[Tuple[str, str]]:
    """
    Load markdown and text files from directory.
    
    Args:
        data_dir: Path to directory containing source files
        
    Returns:
        List of (filename, content) tuples
    """
    files = []
    if not data_dir.exists():
        logger.warning(f"Data directory {data_dir} does not exist")
        return files
    
    for file_path in data_dir.glob("*.md"):
        try:
            content = file_path.read_text(encoding="utf-8")
            files.append((file_path.name, content))
            logger.info(f"Loaded {file_path.name} ({len(content)} chars)")
        except Exception as e:
            logger.error(f"Error loading {file_path}: {e}")
    
    for file_path in data_dir.glob("*.txt"):
        try:
            content = file_path.read_text(encoding="utf-8")
            files.append((file_path.name, content))
            logger.info(f"Loaded {file_path.name} ({len(content)} chars)")
        except Exception as e:
            logger.error(f"Error loading {file_path}: {e}")
    
    return files

