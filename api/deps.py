"""Dependency injection helpers for FastAPI."""
import logging
from typing import AsyncGenerator, Optional
import psycopg
from psycopg.rows import dict_row
from openai import AsyncOpenAI

from api.config import settings

logger = logging.getLogger(__name__)


class EmbeddingClient:
    """Adapter for embedding models."""
    
    def __init__(self, client: AsyncOpenAI, model: str):
        self.client = client
        self.model = model
    
    async def embed(self, texts: list[str], batch_size: int = 100) -> list[list[float]]:
        """Generate embeddings for a list of texts."""
        all_embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            try:
                response = await self.client.embeddings.create(
                    model=self.model,
                    input=batch
                )
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)
            except Exception as e:
                logger.error(f"Embedding error for batch {i}: {e}")
                raise
        return all_embeddings


class LLMClient:
    """Adapter for LLM chat completion."""
    
    def __init__(self, client: AsyncOpenAI, model: str):
        self.client = client
        self.model = model
    
    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Generate chat completion."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM completion error: {e}")
            raise


# Global clients (initialized in startup)
_openai_client: Optional[AsyncOpenAI] = None
_embedding_client: Optional[EmbeddingClient] = None
_llm_client: Optional[LLMClient] = None


def get_openai_client() -> AsyncOpenAI:
    """Get or create OpenAI client."""
    global _openai_client
    if _openai_client is None:
        _openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _openai_client


def get_embedding_client() -> EmbeddingClient:
    """Get or create embedding client."""
    global _embedding_client
    if _embedding_client is None:
        client = get_openai_client()
        _embedding_client = EmbeddingClient(client, settings.embed_model)
    return _embedding_client


def get_llm_client() -> LLMClient:
    """Get or create LLM client."""
    global _llm_client
    if _llm_client is None:
        client = get_openai_client()
        _llm_client = LLMClient(client, settings.llm_model)
    return _llm_client


async def get_db() -> AsyncGenerator[psycopg.AsyncConnection, None]:
    """Get database connection."""
    # Parse DSN and create async connection
    dsn = settings.db_dsn.replace("postgresql+psycopg://", "postgresql://")
    conn = await psycopg.AsyncConnection.connect(dsn, row_factory=dict_row)
    try:
        yield conn
    finally:
        await conn.close()

