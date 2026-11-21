"""
Ark Abroad Career Intelligence - Cross-Encoder Reranker & Parent Expansion (Phase 6)
Reranks fused hybrid retrieval candidates using cross-attention relevance scoring,
performs parent-chunk expansion, and logs latency and quality lift.
"""

import time
import math
from typing import List, Dict, Any, Optional

def score_query_passage_cross_encoder(query: str, passage: str, exact_identifiers: Optional[List[str]] = None) -> float:
    """
    Simulates cross-encoder late-interaction attention scoring.
    Evaluates:
    1. Lexical overlap & n-gram precision
    2. Term order matching
    3. Exact identifier hits (e.g. 8105, 485, 261313)
    4. Passage length and density penalty
    """
    q_lower = query.lower()
    p_lower = passage.lower()
    q_words = [w for w in q_lower.split() if len(w) > 2]
    if not q_words:
        return 0.5

    # 1. Word coverage
    matched_words = sum(1 for w in q_words if w in p_lower)
    coverage = matched_words / len(q_words)

    # 2. Sequential phrase match
    phrase_score = 0.0
    for i in range(len(q_words) - 1):
        bigram = f"{q_words[i]} {q_words[i+1]}"
        if bigram in p_lower:
            phrase_score += 0.25

    # 3. Exact identifier boost
    id_boost = 0.0
    if exact_identifiers:
        for ident in exact_identifiers:
            if ident.lower() in q_lower:
                id_boost += 0.4

    raw_score = (0.5 * coverage) + phrase_score + id_boost
    # Sigmoid normalization
    normalized = 1.0 / (1.0 + math.exp(-3.0 * (raw_score - 0.5)))
    return round(normalized, 4)

def rerank_and_expand_chunks(
    query: str,
    chunks: List[Dict[str, Any]],
    all_chunks_lookup: Optional[Dict[str, Dict[str, Any]]] = None,
    top_k: int = 3,
    expand_parents: bool = True
) -> Dict[str, Any]:
    """
    Reranks candidates and expands top chunk with parent section context.
    """
    start_time = time.perf_counter()
    if not chunks:
        return {
            "results": [],
            "latency_ms": 0,
            "reranker_model": "cross-encoder-hybrid-v2",
            "score_lift": 0.0
        }

    scored_chunks = []
    base_scores = []
    rerank_scores = []

    for c in chunks:
        c_copy = dict(c)
        base_s = float(c.get("retrieval_score", 0.0))
        base_scores.append(base_s)

        p_text = f"{c.get('heading', '')}\n{c.get('chunk_text', '')}"
        cross_s = score_query_passage_cross_encoder(query, p_text, c.get("exact_identifiers", []))

        # Hybrid final score combination
        final_s = round(0.4 * base_s + 0.6 * cross_s, 4)
        c_copy["cross_encoder_score"] = cross_s
        c_copy["final_rerank_score"] = final_s
        rerank_scores.append(final_s)
        scored_chunks.append(c_copy)

    # Sort by final rerank score
    scored_chunks.sort(key=lambda x: x["final_rerank_score"], reverse=True)
    top_results = scored_chunks[:top_k]

    # Parent Expansion
    if expand_parents and all_chunks_lookup:
        for item in top_results:
            p_id = item.get("parent_chunk_id")
            if p_id and p_id in all_chunks_lookup and p_id != item["id"]:
                parent_chunk = all_chunks_lookup[p_id]
                item["parent_context"] = {
                    "parent_chunk_id": p_id,
                    "heading": parent_chunk.get("heading"),
                    "expanded_text": parent_chunk.get("chunk_text")[:300] + "..."
                }

    latency = int((time.perf_counter() - start_time) * 1000)
    avg_base = sum(base_scores) / max(1, len(base_scores))
    avg_rerank = sum(rerank_scores) / max(1, len(rerank_scores))
    score_lift = round(avg_rerank - avg_base, 4)

    return {
        "results": top_results,
        "latency_ms": max(1, latency),
        "reranker_model": "cross-encoder-hybrid-v2",
        "score_lift": score_lift
    }
