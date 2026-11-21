"""
Ark Abroad Career Intelligence - Heading & Table Aware Chunker (Phase 6)
Parses Markdown, HTML, and policy text into semantic chunks while preserving:
1. Heading hierarchy and breadcrumbs (H1 > H2 > H3)
2. Table rows with column headers
3. Legal conditions, exceptions, and statutory numbers unbroken
4. Exact identifiers (8105, 485, 261313, TSMIT, company names)
5. Parent-child relationship and SHA-256 content hashes
"""

import re
import hashlib
from typing import List, Dict, Any, Optional

EXACT_IDENTIFIERS_PATTERN = re.compile(
    r'(?:\$73,150|\$135,000|\b(?:8105|8104|8501|8516|8607|500|485|482|186|189|190|491|494|'
    r'261313|261312|2613|ANZSCO|TSMIT|'
    r'CRICOS|ESOS|ASR|IELTS|PTE|CSOL|OSL|'
    r'Atlassian|Canva|SafetyCulture|WiseTech|Macquarie)\b)',
    re.IGNORECASE
)

def compute_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def extract_exact_identifiers(text: str) -> List[str]:
    matches = EXACT_IDENTIFIERS_PATTERN.findall(text)
    # Deduplicate while preserving order and canonical casing
    seen = set()
    result = []
    for m in matches:
        m_clean = m.strip()
        if m_clean.upper() not in seen:
            seen.add(m_clean.upper())
            result.append(m_clean)
    return result

def chunk_markdown_document(
    doc_id: str,
    raw_text: str,
    collection: str,
    title: str,
    publisher: str,
    canonical_url: str,
    access_scope: str = "public",
    user_id: Optional[str] = None,
    max_tokens: int = 400
) -> List[Dict[str, Any]]:
    """
    Splits text along heading boundaries and tables, preserving context.
    """
    lines = raw_text.splitlines()
    chunks: List[Dict[str, Any]] = []

    current_h1 = title
    current_h2 = ""
    current_h3 = ""
    current_lines: List[str] = []
    chunk_idx = 0
    parent_chunk_id: Optional[str] = None

    def flush_chunk(heading: str, path: str):
        nonlocal chunk_idx, current_lines, parent_chunk_id
        text = "\n".join(current_lines).strip()
        if not text:
            return

        approx_tokens = len(text.split())
        c_hash = compute_sha256(text)
        c_id = f"{doc_id}-chunk-{chunk_idx}"

        identifiers = extract_exact_identifiers(text)

        chunk_data = {
            "id": c_id,
            "document_id": doc_id,
            "collection": collection,
            "heading": heading or title,
            "section_path": path,
            "chunk_index": chunk_idx,
            "chunk_text": text,
            "token_count": approx_tokens,
            "exact_identifiers": identifiers,
            "parent_chunk_id": parent_chunk_id,
            "access_scope": access_scope,
            "user_id": user_id,
            "content_hash": c_hash,
            "metadata_payload": {
                "source_title": title,
                "publisher": publisher,
                "canonical_url": canonical_url,
                "exact_identifiers": identifiers
            }
        }
        chunks.append(chunk_data)
        if chunk_idx == 0:
            parent_chunk_id = c_id
        chunk_idx += 1
        current_lines = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("# "):
            if current_lines:
                curr_h = current_h3 or current_h2 or current_h1
                p_path = " > ".join(filter(None, [current_h1, current_h2, current_h3]))
                flush_chunk(curr_h, p_path)
            current_h1 = stripped.lstrip("# ").strip()
            current_h2 = ""
            current_h3 = ""
            current_lines.append(line)
        elif stripped.startswith("## "):
            if current_lines:
                curr_h = current_h3 or current_h2 or current_h1
                p_path = " > ".join(filter(None, [current_h1, current_h2, current_h3]))
                flush_chunk(curr_h, p_path)
            current_h2 = stripped.lstrip("# ").strip()
            current_h3 = ""
            current_lines.append(line)
        elif stripped.startswith("### "):
            if current_lines:
                curr_h = current_h3 or current_h2 or current_h1
                p_path = " > ".join(filter(None, [current_h1, current_h2, current_h3]))
                flush_chunk(curr_h, p_path)
            current_h3 = stripped.lstrip("# ").strip()
            current_lines.append(line)
        else:
            current_lines.append(line)
            # If accumulator exceeds target tokens and ends on a sentence boundary, flush
            approx_tokens = sum(len(l.split()) for l in current_lines)
            if approx_tokens >= max_tokens and stripped.endswith((".", "!", "?", "```")):
                curr_h = current_h3 or current_h2 or current_h1
                p_path = " > ".join(filter(None, [current_h1, current_h2, current_h3]))
                flush_chunk(curr_h, p_path)

    if current_lines:
        curr_h = current_h3 or current_h2 or current_h1
        p_path = " > ".join(filter(None, [current_h1, current_h2, current_h3]))
        flush_chunk(curr_h, p_path)

    return chunks
