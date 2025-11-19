"""Text chunking utilities."""
import re
import logging
import tiktoken

logger = logging.getLogger(__name__)

# Use cl100k_base encoding (used by GPT-3.5/GPT-4)
_encoding = tiktoken.get_encoding("cl100k_base")


def estimate_tokens(text: str) -> int:
    """Estimate token count for text."""
    return len(_encoding.encode(text))


def chunk_text(
    text: str,
    target_tokens: int = 350,
    overlap_tokens: int = 50,
    min_chunk_size: int = 50
) -> list[str]:
    """
    Split text into chunks with overlap.
    
    Strategy:
    1. Split on double newlines (paragraphs)
    2. Split on single newlines
    3. Split on sentence boundaries
    4. If still too large, split on words
    
    Args:
        text: Text to chunk
        target_tokens: Target tokens per chunk
        overlap_tokens: Overlap tokens between chunks
        min_chunk_size: Minimum chunk size in characters
        
    Returns:
        List of text chunks
    """
    if not text.strip():
        return []
    
    # First, split on headings (markdown style)
    sections = re.split(r'\n(?=#{1,3}\s)', text)
    
    chunks = []
    current_chunk = ""
    
    for section in sections:
        section = section.strip()
        if not section:
            continue
        
        # If section fits, add it
        if estimate_tokens(current_chunk + "\n\n" + section) <= target_tokens:
            if current_chunk:
                current_chunk += "\n\n" + section
            else:
                current_chunk = section
        else:
            # Save current chunk if it exists
            if current_chunk and len(current_chunk) >= min_chunk_size:
                chunks.append(current_chunk)
            
            # Process section: split on paragraphs
            paragraphs = re.split(r'\n\n+', section)
            for para in paragraphs:
                para = para.strip()
                if not para:
                    continue
                
                para_tokens = estimate_tokens(para)
                
                if para_tokens <= target_tokens:
                    # Para fits, add to current chunk
                    if estimate_tokens(current_chunk + "\n\n" + para) <= target_tokens:
                        if current_chunk:
                            current_chunk += "\n\n" + para
                        else:
                            current_chunk = para
                    else:
                        # Save current and start new
                        if current_chunk and len(current_chunk) >= min_chunk_size:
                            chunks.append(current_chunk)
                        current_chunk = para
                else:
                    # Para too large, split on sentences
                    if current_chunk and len(current_chunk) >= min_chunk_size:
                        chunks.append(current_chunk)
                        current_chunk = ""
                    
                    sentences = re.split(r'(?<=[.!?])\s+', para)
                    for sent in sentences:
                        sent = sent.strip()
                        if not sent:
                            continue
                        
                        if estimate_tokens(current_chunk + " " + sent) <= target_tokens:
                            if current_chunk:
                                current_chunk += " " + sent
                            else:
                                current_chunk = sent
                        else:
                            if current_chunk and len(current_chunk) >= min_chunk_size:
                                chunks.append(current_chunk)
                            current_chunk = sent
    
    # Add final chunk
    if current_chunk and len(current_chunk) >= min_chunk_size:
        chunks.append(current_chunk)
    
    # Apply overlap between chunks
    if overlap_tokens > 0 and len(chunks) > 1:
        overlapped_chunks = [chunks[0]]
        for i in range(1, len(chunks)):
            prev_chunk = chunks[i - 1]
            curr_chunk = chunks[i]
            
            # Get last N tokens from previous chunk
            prev_tokens = _encoding.encode(prev_chunk)
            if len(prev_tokens) > overlap_tokens:
                overlap_text = _encoding.decode(prev_tokens[-overlap_tokens:])
                overlapped_chunk = overlap_text + " " + curr_chunk
                overlapped_chunks.append(overlapped_chunk)
            else:
                overlapped_chunks.append(curr_chunk)
        
        chunks = overlapped_chunks
    
    logger.debug(f"Created {len(chunks)} chunks from text ({len(text)} chars)")
    return chunks

