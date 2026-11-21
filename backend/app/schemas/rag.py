"""
Ark Abroad Career Intelligence - Hybrid RAG & Retrieval Schemas (Phase 6)
Pydantic schemas for hybrid search, citation generation, corpus ingestion, and evaluation benchmarking.
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class RagSearchIn(BaseModel):
    query: str
    collection: Optional[str] = "all"
    top_k: Optional[int] = 5
    strategy: Optional[str] = "rrf" # 'dense_only', 'bm25_only', 'rrf', 'dbsf', 'reranked_hybrid'
    rerank: Optional[bool] = True
    expand_parents: Optional[bool] = True
    subclass_or_condition: Optional[str] = None

class RagChunkOut(BaseModel):
    id: str
    document_id: str
    collection: str
    heading: str
    section_path: Optional[str] = None
    chunk_text: str
    token_count: int = 0
    exact_identifiers: List[str] = []
    retrieval_score: float = 0.0
    retrieval_method: str = "hybrid_rrf"
    access_scope: str = "public"
    content_hash: str
    parent_context: Optional[Dict[str, Any]] = None
    metadata_payload: Dict[str, Any] = {}

class RagSearchOut(BaseModel):
    query: str
    strategy: str
    total_found: int
    results: List[RagChunkOut]
    latency_ms: int = 0
    corpus_version: str = "v2026.11.01"

class RagQueryIn(BaseModel):
    query: str
    collection: Optional[str] = "all"
    subclass_or_condition: Optional[str] = None
    user_context: Optional[Dict[str, Any]] = None
    rerank: Optional[bool] = True

class RagCitation(BaseModel):
    source_id: str
    title: str
    publisher: str
    url: Optional[str] = ""
    section: Optional[str] = None
    content_hash: str
    exact_passage: str

class RagQueryOut(BaseModel):
    query: str
    answer: str
    topic: Optional[str] = None
    citations: List[RagCitation]
    primary_source: Optional[Dict[str, Any]] = None
    routing_decision: Dict[str, Any] = {}
    retrieved_chunk_count: int = 0
    disclaimer: str

class CollectionSummary(BaseModel):
    name: str
    display_title: str
    document_count: int
    chunk_count: int
    access_scope: str
    description: str

class IngestionStatusOut(BaseModel):
    status: str
    documents_ingested: int
    total_chunks_indexed: int
    corpus_version: str

class BenchmarkReportOut(BaseModel):
    timestamp: str
    corpus_version: str
    indexed_chunks: int
    strategies_compared: List[str]
    benchmark_results: Dict[str, Any]
    recommended_strategy: str
    selection_rationale: str
