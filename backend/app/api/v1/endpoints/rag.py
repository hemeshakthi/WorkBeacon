"""
Ark Abroad Career Intelligence - Hybrid RAG & Knowledge Ingestion API (Phase 6)
Endpoints for:
1. Hybrid semantic + BM25 search with RRF & DBSF fusion
2. Source-grounded Q&A with exact citations & prompt-injection defense
3. Adaptive query routing
4. Public & private corpora ingestion with tenant isolation
5. Comprehensive evaluation benchmarking
"""

import time
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import CorpusDocument, DocumentChunk, RetrievalBenchmarkRun
from backend.app.schemas.rag import (
    RagSearchIn, RagSearchOut, RagChunkOut,
    RagQueryIn, RagQueryOut, RagCitation,
    CollectionSummary, IngestionStatusOut, BenchmarkReportOut
)
from backend.app.services.vector_store import global_vector_store
from backend.app.services.reranker import rerank_and_expand_chunks
from backend.app.services.adaptive_router import route_query_intent
from backend.app.services.source_grounded_generator import generate_source_grounded_answer
from backend.app.services.ingestion_service import seed_public_corpora, ingest_user_private_evidence
from backend.app.services.rag_evaluator import run_full_rag_benchmark

router = APIRouter()

def ensure_corpora_initialized(db: Session):
    if len(global_vector_store.chunks) == 0:
        seed_public_corpora(db)

@router.post("/rag/search", response_model=RagSearchOut)
def hybrid_rag_search(
    search_in: RagSearchIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Executes hybrid dense + BM25 search across configured collections with RRF or DBSF fusion.
    Enforces tenant isolation for private evidence.
    """
    t_start = time.perf_counter()
    ensure_corpora_initialized(db)

    # Filter definition
    query_filter = {
        "user_id": current_user.id,
        "collection": search_in.collection,
        "subclass_or_condition": search_in.subclass_or_condition
    }

    top_k = search_in.top_k or 5
    strat = (search_in.strategy or "rrf").lower()

    if strat == "dense_only":
        dense_hits = global_vector_store.dense_search(search_in.query, query_filter, top_k=top_k)
        results = [dict(c, retrieval_score=s, retrieval_method="dense_cosine") for c, s in dense_hits]
    elif strat == "bm25_only":
        sparse_hits = global_vector_store.sparse_search(search_in.query, query_filter, top_k=top_k)
        results = [dict(c, retrieval_score=s, retrieval_method="sparse_bm25") for c, s in sparse_hits]
    elif strat == "dbsf":
        results = global_vector_store.hybrid_dbsf(search_in.query, query_filter, top_k=top_k)
    else: # Default RRF
        results = global_vector_store.hybrid_rrf(search_in.query, query_filter, top_k=top_k * 2 if search_in.rerank else top_k)

    # Optional Reranking & Parent Expansion
    if search_in.rerank and results:
        rerank_output = rerank_and_expand_chunks(
            query=search_in.query,
            chunks=results,
            all_chunks_lookup=global_vector_store.chunks,
            top_k=top_k,
            expand_parents=search_in.expand_parents or True
        )
        results = rerank_output["results"]

    latency = int((time.perf_counter() - t_start) * 1000)

    formatted_results = [
        RagChunkOut(
            id=r["id"],
            document_id=r["document_id"],
            collection=r["collection"],
            heading=r.get("heading", "Section"),
            section_path=r.get("section_path"),
            chunk_text=r["chunk_text"],
            token_count=r.get("token_count", 0),
            exact_identifiers=r.get("exact_identifiers", []),
            retrieval_score=r.get("final_rerank_score", r.get("retrieval_score", 0.0)),
            retrieval_method=r.get("retrieval_method", "hybrid_rrf"),
            access_scope=r.get("access_scope", "public"),
            content_hash=r.get("content_hash", ""),
            parent_context=r.get("parent_context"),
            metadata_payload=r.get("metadata_payload", {})
        )
        for r in results
    ]

    return RagSearchOut(
        query=search_in.query,
        strategy=strat,
        total_found=len(formatted_results),
        results=formatted_results,
        latency_ms=latency,
        corpus_version=global_vector_store.corpus_version
    )

@router.post("/rag/query", response_model=RagQueryOut)
def source_grounded_rag_query(
    query_in: RagQueryIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    End-to-end source-grounded answering:
    1. Adaptive Query Routing
    2. Hybrid Retrieval + Reranking
    3. Untrusted Passage Neutralization & Citation Grounding
    """
    ensure_corpora_initialized(db)

    # 1. Adaptive Routing
    routing = route_query_intent(query_in.query)

    # 2. Ingest private candidate evidence if query targets candidate
    if routing["target_collection"] == "user_private_candidate":
        ingest_user_private_evidence(db, current_user.id)

    # 3. Determine search collection
    target_coll = query_in.collection if query_in.collection and query_in.collection != "all" else routing["target_collection"]

    query_filter = {
        "user_id": current_user.id,
        "collection": target_coll,
        "subclass_or_condition": query_in.subclass_or_condition
    }

    # 4. Hybrid Retrieval & Rerank
    fused_chunks = global_vector_store.hybrid_rrf(query_in.query, query_filter, top_k=6)
    if query_in.rerank and fused_chunks:
        rerank_output = rerank_and_expand_chunks(
            query=query_in.query,
            chunks=fused_chunks,
            all_chunks_lookup=global_vector_store.chunks,
            top_k=3,
            expand_parents=True
        )
        fused_chunks = rerank_output["results"]

    # 5. Generate source-grounded response with citations
    answer_payload = generate_source_grounded_answer(
        query=query_in.query,
        retrieved_chunks=fused_chunks,
        user_context=query_in.user_context,
        routing_info=routing
    )

    return RagQueryOut(
        query=query_in.query,
        answer=answer_payload["answer"],
        topic=answer_payload.get("topic"),
        citations=[
            RagCitation(
                source_id=c["source_id"],
                title=c["title"],
                publisher=c["publisher"],
                url=c.get("url"),
                section=c.get("section"),
                content_hash=c["content_hash"],
                exact_passage=c["exact_passage"]
            )
            for c in answer_payload["citations"]
        ],
        primary_source=answer_payload.get("primary_source"),
        routing_decision=routing,
        retrieved_chunk_count=answer_payload["retrieved_chunk_count"],
        disclaimer=answer_payload["disclaimer"]
    )

@router.post("/rag/ingest", response_model=IngestionStatusOut)
def trigger_public_ingestion(
    force_reload: bool = Query(False),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Triggers ingestion and vectorization of official public corpora."""
    status = seed_public_corpora(db, force_reload=force_reload)
    return IngestionStatusOut(
        status=status["status"],
        documents_ingested=status.get("documents_ingested", 0),
        total_chunks_indexed=status.get("total_chunks_indexed", len(global_vector_store.chunks)),
        corpus_version=global_vector_store.corpus_version
    )

@router.post("/rag/ingest/private")
def trigger_private_candidate_ingestion(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Ingests authenticated user's confirmed resume, projects, and target roles into private collection."""
    res = ingest_user_private_evidence(db, current_user.id)
    return res

@router.get("/rag/collections", response_model=List[CollectionSummary])
def list_rag_collections(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists the 6 knowledge corpora collections with statistics and descriptions."""
    ensure_corpora_initialized(db)

    collection_meta = [
        {
            "name": "ark_methodology",
            "display_title": "Ark Outreach & Networking Methodology",
            "access_scope": "public",
            "description": "High-signal cold outreach rules, single-question constraint, word count limits, and conversion principles."
        },
        {
            "name": "australia_visa_official",
            "display_title": "Australian Official Visa & Statutory Work Rights",
            "access_scope": "public",
            "description": "Condition 8105/8104 regulations, Subclasses 500, 485, 482 Skills in Demand, 186, and General Skilled Migration."
        },
        {
            "name": "australia_employment",
            "display_title": "Fair Work Act 2009 & Employment Standards",
            "access_scope": "public",
            "description": "Section 12 vocational placements, unpaid internship criteria, Modern Awards, and National Employment Standards."
        },
        {
            "name": "australia_labour_market",
            "display_title": "Jobs & Skills Australia Labour Market Data",
            "access_scope": "public",
            "description": "Occupation Shortage List (OSL), Core Skills list, Software Engineer (261313) demand, and TSMIT benchmarks."
        },
        {
            "name": "company_public_research",
            "display_title": "Australian Tech Company Profiles & Engineering Publications",
            "access_scope": "public",
            "description": "Public engineering stacks, distributed architectures, and company culture for Atlassian, Canva, and top employers."
        },
        {
            "name": "user_private_candidate",
            "display_title": "My Private Verified Candidate Evidence",
            "access_scope": "private",
            "description": "Your confirmed project architecture, skills, and resume evidence. Multi-tenant isolated."
        }
    ]

    summaries = []
    for m in collection_meta:
        c_name = m["name"]
        doc_count = db.query(CorpusDocument).filter(CorpusDocument.collection == c_name).count()
        chunk_count = sum(1 for c in global_vector_store.chunks.values() if c.get("collection") == c_name)
        summaries.append(CollectionSummary(
            name=c_name,
            display_title=m["display_title"],
            document_count=doc_count,
            chunk_count=chunk_count,
            access_scope=m["access_scope"],
            description=m["description"]
        ))

    return summaries

@router.get("/rag/benchmark", response_model=BenchmarkReportOut)
def run_retrieval_benchmark(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Executes or returns the offline evaluation benchmark across Dense, BM25, RRF, DBSF, and Reranked Hybrid.
    """
    ensure_corpora_initialized(db)
    report = run_full_rag_benchmark()

    # Store benchmark run in DB
    winner = report["recommended_strategy"]
    winner_metrics = report["benchmark_results"].get(winner, {})

    b_run = RetrievalBenchmarkRun(
        strategy=winner,
        corpus_version=report["corpus_version"],
        recall_at_5=winner_metrics.get("recall_at_5", 0.0),
        precision_at_5=winner_metrics.get("precision_at_5", 0.0),
        mrr=winner_metrics.get("mrr", 0.0),
        ndcg=winner_metrics.get("ndcg_at_5", 0.0),
        exact_code_recall=winner_metrics.get("exact_code_recall", 0.0),
        latency_ms=int(winner_metrics.get("latency_ms", 0)),
        report_payload=report
    )
    db.add(b_run)
    db.commit()

    return BenchmarkReportOut(
        timestamp=report["timestamp"],
        corpus_version=report["corpus_version"],
        indexed_chunks=report["indexed_chunks"],
        strategies_compared=report["strategies_compared"],
        benchmark_results=report["benchmark_results"],
        recommended_strategy=report["recommended_strategy"],
        selection_rationale=report["selection_rationale"]
    )
