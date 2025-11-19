-- Main documents table for storing SEL content
CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id TEXT,
    source_title TEXT,
    publisher TEXT,
    published_at TIMESTAMPTZ,
    grade_band TEXT,                  -- 'K-2'|'3-5'|'6-8'|'9-12'|'all'
    casel_competencies TEXT[],        -- CASEL 5 subset
    tags TEXT[],
    content TEXT NOT NULL,
    content_tsv tsvector,
    doc_hash TEXT UNIQUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Add embedding column only if pgvector is available
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector') THEN
        ALTER TABLE documents ADD COLUMN IF NOT EXISTS embedding vector(1536);
    END IF;
END $$;

-- Create trigger to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_documents_updated_at BEFORE UPDATE ON documents
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

