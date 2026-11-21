-- Ark Abroad Career Intelligence - Phase 6: Knowledge Ingestion, Hybrid RAG, Reranking
-- Migration 006: Corpus Documents, Document Chunks, and Benchmark Records

-- 1. Corpus Documents
CREATE TABLE IF NOT EXISTS corpus_documents (
    id VARCHAR(36) PRIMARY KEY,
    collection VARCHAR(100) NOT NULL, -- ark_methodology, australia_visa_official, australia_employment, australia_labour_market, company_public_research, user_private_candidate, user_private_contacts
    title VARCHAR(255) NOT NULL,
    publisher VARCHAR(255) NOT NULL,
    canonical_url TEXT,
    document_type VARCHAR(50) DEFAULT 'policy_document',
    content_hash VARCHAR(64) NOT NULL,
    version VARCHAR(50) DEFAULT 'v2026.11.01',
    raw_content TEXT NOT NULL,
    effective_from DATE,
    effective_to DATE,
    is_current BOOLEAN DEFAULT TRUE,
    access_scope VARCHAR(50) DEFAULT 'public', -- 'public' or 'private'
    user_id VARCHAR(36) REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_corpus_docs_collection ON corpus_documents(collection);
CREATE INDEX IF NOT EXISTS idx_corpus_docs_user ON corpus_documents(user_id);
CREATE INDEX IF NOT EXISTS idx_corpus_docs_scope ON corpus_documents(access_scope);

-- 2. Document Chunks (Heading & Table Aware)
CREATE TABLE IF NOT EXISTS document_chunks (
    id VARCHAR(36) PRIMARY KEY,
    document_id VARCHAR(36) NOT NULL REFERENCES corpus_documents(id) ON DELETE CASCADE,
    collection VARCHAR(100) NOT NULL,
    heading VARCHAR(255),
    section_path VARCHAR(255),
    chunk_index INT NOT NULL DEFAULT 0,
    chunk_text TEXT NOT NULL,
    token_count INT DEFAULT 0,
    exact_identifiers JSON DEFAULT '[]', -- list of strings e.g. ["8105", "485", "261313", "TSMIT"]
    vector_id VARCHAR(100),
    parent_chunk_id VARCHAR(36),
    access_scope VARCHAR(50) DEFAULT 'public',
    user_id VARCHAR(36) REFERENCES users(id) ON DELETE CASCADE,
    content_hash VARCHAR(64) NOT NULL,
    metadata_payload JSON DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_doc_chunks_doc ON document_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_doc_chunks_collection ON document_chunks(collection);
CREATE INDEX IF NOT EXISTS idx_doc_chunks_user ON document_chunks(user_id);
CREATE INDEX IF NOT EXISTS idx_doc_chunks_scope ON document_chunks(access_scope);

-- 3. Retrieval Benchmark Runs
CREATE TABLE IF NOT EXISTS retrieval_benchmark_runs (
    id VARCHAR(36) PRIMARY KEY,
    strategy VARCHAR(100) NOT NULL, -- 'dense_only', 'bm25_only', 'rrf', 'dbsf', 'reranked_hybrid'
    corpus_version VARCHAR(50) DEFAULT 'v2026.11.01',
    recall_at_5 FLOAT NOT NULL DEFAULT 0.0,
    precision_at_5 FLOAT NOT NULL DEFAULT 0.0,
    mrr FLOAT NOT NULL DEFAULT 0.0,
    ndcg FLOAT NOT NULL DEFAULT 0.0,
    exact_code_recall FLOAT NOT NULL DEFAULT 0.0,
    latency_ms INT DEFAULT 0,
    report_payload JSON DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
