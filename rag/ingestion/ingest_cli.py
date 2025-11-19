"""CLI for ingesting documents into the database."""
import asyncio
import argparse
import logging
from pathlib import Path
from typing import Optional, List
import sys

from rag.ingestion.loaders import load_markdown_files
from rag.ingestion.clean import clean_text, extract_metadata
from rag.ingestion.chunk import chunk_text
from rag.ingestion.labelers import infer_grade_band, infer_casel_competencies
from rag.ingestion.embed import compute_doc_hash, generate_embeddings
from rag.retrieval.store_pg import upsert_document
from api.deps import get_openai_client, get_embedding_client
from api.config import settings
import psycopg

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def ingest_directory(
    data_path: Path,
    default_grade: Optional[str] = None,
    default_casel: Optional[List[str]] = None
) -> tuple[int, int]:
    """
    Ingest all documents from a directory.
    
    Args:
        data_path: Path to directory containing source files
        default_grade: Default grade band if inference fails
        default_casel: Default CASEL competencies if inference fails
        
    Returns:
        Tuple of (documents_processed, chunks_created)
    """
    # Load files
    files = load_markdown_files(data_path)
    if not files:
        logger.warning(f"No files found in {data_path}")
        return 0, 0
    
    # Initialize clients
    embed_client = get_embedding_client()
    
    # Connect to database
    dsn = settings.db_dsn.replace("postgresql+psycopg://", "postgresql://")
    conn = await psycopg.AsyncConnection.connect(dsn)
    
    documents_processed = 0
    chunks_created = 0
    
    try:
        for filename, content in files:
            logger.info(f"Processing {filename}...")
            
            # Clean
            cleaned = clean_text(content)
            metadata = extract_metadata(cleaned)
            
            # Chunk
            chunks = chunk_text(cleaned)
            logger.info(f"  Created {len(chunks)} chunks")
            
            # Generate embeddings for all chunks
            embeddings = await generate_embeddings(chunks, embed_client)
            
            # Process each chunk
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                # Infer labels
                grade_band = infer_grade_band(chunk, default=default_grade or "all")
                casel = infer_casel_competencies(chunk, default=default_casel or [])
                
                # Compute hash
                source_id = f"{filename}-chunk-{i}"
                doc_hash = compute_doc_hash(chunk, source_id)
                
                # Upsert
                await upsert_document(
                    conn=conn,
                    source_id=source_id,
                    source_title=metadata.get('title') or filename,
                    publisher=metadata.get('publisher'),
                    published_at=None,
                    grade_band=grade_band,
                    casel_competencies=casel,
                    tags=[],
                    content=chunk,
                    embedding=embedding,
                    doc_hash=doc_hash
                )
                chunks_created += 1
            
            documents_processed += 1
        
        await conn.close()
        logger.info(f"Ingestion complete: {documents_processed} documents, {chunks_created} chunks")
        return documents_processed, chunks_created
        
    except Exception as e:
        logger.error(f"Ingestion error: {e}", exc_info=True)
        await conn.close()
        raise


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Ingest documents into SEL Coach database")
    parser.add_argument(
        "--path",
        type=str,
        required=True,
        help="Path to directory containing source files"
    )
    parser.add_argument(
        "--default-grade",
        type=str,
        default=None,
        help="Default grade band (K-2, 3-5, 6-8, 9-12, all)"
    )
    parser.add_argument(
        "--default-casel",
        type=str,
        default=None,
        help="Default CASEL competencies (comma-separated)"
    )
    
    args = parser.parse_args()
    
    data_path = Path(args.path)
    if not data_path.exists():
        logger.error(f"Path does not exist: {data_path}")
        sys.exit(1)
    
    default_casel = None
    if args.default_casel:
        default_casel = [c.strip() for c in args.default_casel.split(",")]
    
    try:
        docs, chunks = asyncio.run(
            ingest_directory(
                data_path,
                default_grade=args.default_grade,
                default_casel=default_casel
            )
        )
        print(f"Success: {docs} documents, {chunks} chunks")
    except Exception as e:
        logger.error(f"Failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

