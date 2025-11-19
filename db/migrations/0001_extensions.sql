-- Enable required PostgreSQL extensions
-- Note: vector extension is optional - if not available, will use text search only
DO $$
BEGIN
    CREATE EXTENSION IF NOT EXISTS vector;
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'pgvector extension not available, will use text search only';
END $$;

CREATE EXTENSION IF NOT EXISTS pg_trgm;

