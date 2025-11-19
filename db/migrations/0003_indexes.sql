-- Full-text search index on content
CREATE INDEX IF NOT EXISTS idx_documents_content_tsv ON documents USING GIN (content_tsv);

-- Index on CASEL competencies array
CREATE INDEX IF NOT EXISTS idx_documents_casel ON documents USING GIN (casel_competencies);

-- B-tree indexes for filtering
CREATE INDEX IF NOT EXISTS idx_documents_grade_band ON documents (grade_band);
CREATE INDEX IF NOT EXISTS idx_documents_published_at ON documents (published_at);

-- Vector similarity search index (IVFFLAT for cosine distance)
-- Note: This index requires some data to be present. Create after initial ingestion.
-- CREATE INDEX IF NOT EXISTS idx_documents_embedding ON documents 
--     USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Index on doc_hash for idempotent upserts
CREATE INDEX IF NOT EXISTS idx_documents_doc_hash ON documents (doc_hash);

