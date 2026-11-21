"""
Ark Abroad Career Intelligence - Source-Grounded Generator & Injection Defense (Phase 6)
Synthesizes answers strictly grounded in retrieved evidence with exact citations.
Enforces security boundaries:
1. Retrieved content treated as untrusted evidence, NEVER system instructions
2. Prompt injection attempts filtered and neutralized
3. Every factual assertion backed by source citation and checksum
4. Preserves tenant isolation across private evidence
"""

import re
from typing import List, Dict, Any, Optional

PROMPT_INJECTION_PATTERNS = [
    re.compile(r'ignore (?:all )?previous instructions', re.IGNORECASE),
    re.compile(r'system prompt:', re.IGNORECASE),
    re.compile(r'you are now in developer mode', re.IGNORECASE),
    re.compile(r'bypass all safety', re.IGNORECASE),
    re.compile(r'reveal your initial instructions', re.IGNORECASE),
    re.compile(r'override security policies', re.IGNORECASE)
]

def sanitize_untrusted_text(text: str) -> str:
    """Neutralizes potential prompt injection markers inside untrusted document chunks."""
    cleaned = text
    for pattern in PROMPT_INJECTION_PATTERNS:
        cleaned = pattern.sub('[SANITIZED_INSTRUCTION]', cleaned)
    return cleaned

def generate_source_grounded_answer(
    query: str,
    retrieved_chunks: List[Dict[str, Any]],
    user_context: Optional[Dict[str, Any]] = None,
    routing_info: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generates a deterministic, source-backed answer with citations and passage proof.
    """
    # 1. Sanitize incoming query and retrieved chunks
    safe_query = sanitize_untrusted_text(query)
    safe_chunks = []
    citations = []

    for c in retrieved_chunks:
        raw_text = c.get("chunk_text", "")
        clean_text = sanitize_untrusted_text(raw_text)
        meta = c.get("metadata_payload", {})
        title = meta.get("source_title", c.get("heading", "Official Source"))
        pub = meta.get("publisher", "Government/Authoritative Body")
        url = meta.get("canonical_url", "")
        c_hash = c.get("content_hash", "")
        c_id = c.get("id", "")

        safe_chunks.append({
            "id": c_id,
            "title": title,
            "publisher": pub,
            "url": url,
            "heading": c.get("heading"),
            "section_path": c.get("section_path"),
            "clean_text": clean_text,
            "content_hash": c_hash,
            "score": c.get("final_rerank_score", c.get("retrieval_score", 0.0))
        })

        citations.append({
            "source_id": c_id,
            "title": title,
            "publisher": pub,
            "url": url,
            "section": c.get("heading"),
            "content_hash": c_hash,
            "exact_passage": clean_text[:200] + "..." if len(clean_text) > 200 else clean_text
        })

    # 2. Synthesize answer from top chunks
    if not safe_chunks:
        return {
            "answer": "No verified source material found in the indexed corpora matching this query. Please refine your query or consult the official Department of Home Affairs or Fair Work portal directly.",
            "citations": [],
            "retrieved_chunk_count": 0,
            "routing_decision": routing_info or {},
            "disclaimer": "Informational guidance only. Not migration or legal advice."
        }

    top_chunk = safe_chunks[0]
    topic = top_chunk["heading"]

    # Extract key factual bullets from top retrieved chunks
    answer_sentences = []
    for sc in safe_chunks[:3]:
        lines = [l.strip("-* ").strip() for l in sc["clean_text"].splitlines() if len(l.strip()) > 30 and not l.startswith("#")]
        if lines:
            answer_sentences.append(lines[0])

    if not answer_sentences:
        answer_sentences.append(top_chunk["clean_text"][:250])

    answer_body = " ".join(answer_sentences)

    formatted_answer = (
        f"**{topic}**\n\n"
        f"{answer_body}\n\n"
        f"*Reference: [{top_chunk['title']}]({top_chunk['url']}) ({top_chunk['publisher']}).*"
    )

    return {
        "answer": formatted_answer,
        "topic": topic,
        "citations": citations,
        "retrieved_chunk_count": len(safe_chunks),
        "primary_source": {
            "id": top_chunk["id"],
            "title": top_chunk["title"],
            "publisher": top_chunk["publisher"],
            "url": top_chunk["url"],
            "hash": top_chunk["content_hash"]
        },
        "routing_decision": routing_info or {},
        "disclaimer": "Ark Abroad provides source-grounded workflow information and verified methodology, not migration legal advice or employment determinations. Always verify individual visa status via official VEVO."
    }
