-- Indexes beyond those implied by PK/UNIQUE constraints.

-- FK lookups: chunks of a document, results of a chunk, evaluations of a question
CREATE INDEX idx_chunks_document        ON document_chunks (document_id);
CREATE INDEX idx_retrieval_chunk        ON retrieval_results (chunk_id);
CREATE INDEX idx_document_topics_topic ON document_topics (topic_id);

-- keyword-search baseline (PostgreSQL full-text search)
CREATE INDEX idx_chunks_tsv ON document_chunks USING GIN (text_tsv);
