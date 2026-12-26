"""Local FAISS RAG pipeline: ingestion, heading-aware chunking, deduplication & retrieval.

Persists index & chunk metadata under VECTOR_INDEX_DIR (gitignored).
Re-indexing deduplicates chunks via deterministic SHA-256 content hashes.
"""

import hashlib
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import faiss
import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import PolicyResource
from app.services.gemini_service import embed_texts

logger = logging.getLogger("avelevate.rag")

INDEX_FILENAME = "index.faiss"
METADATA_FILENAME = "metadata.json"
MANIFEST_FILENAME = "manifest.json"


def _store_dir() -> Path:
    path = Path(get_settings().vector_index_dir).resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def _chunk_hash(doc_name: str, section: str, text: str) -> str:
    norm = re.sub(r"\s+", " ", f"{doc_name}|{section}|{text}".strip().lower())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:20]


def _extract_markdown_sections(raw_text: str, fallback_title: str) -> list[tuple[str, str]]:
    """Split markdown by `## ` headings while preserving title and section metadata."""
    lines = raw_text.splitlines()
    doc_title = fallback_title
    sections: list[tuple[str, list[str]]] = []
    current_heading = "Overview"
    current_lines: list[str] = []

    for line in lines:
        if line.startswith("# ") and doc_title == fallback_title:
            doc_title = line[2:].strip()
            continue
        if line.startswith("## "):
            if current_lines:
                body = "\n".join(current_lines).strip()
                if body:
                    sections.append((current_heading, body))
            current_heading = line[3:].strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        body = "\n".join(current_lines).strip()
        if body:
            sections.append((current_heading, body))

    if not sections and raw_text.strip():
        sections.append(("Overview", raw_text.strip()))
    return [(h, b) for h, b in sections if len(b) > 25]


def _infer_department_scope(filename: str, raw_text: str) -> str | None:
    low = filename.lower()
    if "engineering" in low or "technology" in low:
        return "Technology"
    if low.startswith("hr_") or "people_ops" in low:
        return "HR"
    if "customer_success" in low:
        return "Customer Success"
    m = re.search(r"\*\*Department:\*\*\s*([A-Za-z ]+)", raw_text)
    if m:
        dept = m.group(1).strip()
        if dept in ("Technology", "HR", "Customer Success"):
            return dept
    return None


def _split_long_text(text: str, max_chars: int = 900, overlap: int = 120) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(0, end - overlap)
    return chunks


def collect_approved_chunks(db: Session) -> tuple[list[dict[str, Any]], list[str], list[int]]:
    """Collect deduplicated chunks from knowledge_base/*.md and approved PolicyResource rows."""
    kb_dir = Path(get_settings().knowledge_base_dir).resolve()
    chunks: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    doc_names: list[str] = []
    indexed_policy_ids: list[int] = []

    if kb_dir.exists():
        for file_path in sorted(kb_dir.glob("*.md")) + sorted(kb_dir.glob("*.txt")):
            raw = file_path.read_text(encoding="utf-8", errors="ignore")
            if not raw.strip():
                continue
            first_h1 = next(
                (ln[2:].strip() for ln in raw.splitlines() if ln.startswith("# ")),
                file_path.stem.replace("_", " ").title(),
            )
            dept_scope = _infer_department_scope(file_path.name, raw)
            category = "Department Guide" if dept_scope else "Approved Company Policy"
            doc_names.append(first_h1)
            for heading, body in _extract_markdown_sections(raw, first_h1):
                for part_idx, part in enumerate(_split_long_text(body)):
                    sec_label = heading if part_idx == 0 else f"{heading} (part {part_idx + 1})"
                    ch_hash = _chunk_hash(first_h1, sec_label, part)
                    if ch_hash in seen_hashes:
                        continue
                    seen_hashes.add(ch_hash)
                    chunks.append(
                        {
                            "chunk_id": ch_hash,
                            "doc_name": first_h1,
                            "section": sec_label,
                            "source_path": f"knowledge_base/{file_path.name}",
                            "category": category,
                            "department_scope": dept_scope,
                            "source_type": "kb_file",
                            "text": part,
                        }
                    )

    # Approved SQLite PolicyResource entries (deduplicated against existing hashes)
    resources = db.scalars(
        select(PolicyResource).where(PolicyResource.is_approved.is_(True)).order_by(PolicyResource.id)
    ).all()
    for res in resources:
        doc_names.append(res.title)
        full_text = f"{res.summary or ''}\n\n{res.content}".strip()
        for part_idx, part in enumerate(_split_long_text(full_text)):
            sec_label = res.category if part_idx == 0 else f"{res.category} (part {part_idx + 1})"
            ch_hash = _chunk_hash(res.title, sec_label, part)
            if ch_hash in seen_hashes:
                continue
            seen_hashes.add(ch_hash)
            chunks.append(
                {
                    "chunk_id": ch_hash,
                    "doc_name": res.title,
                    "section": sec_label,
                    "source_path": res.source_path or f"policy_resources/{res.id}",
                    "category": res.category,
                    "department_scope": res.department_scope,
                    "source_type": "policy_resource",
                    "policy_resource_id": res.id,
                    "text": part,
                }
            )
        indexed_policy_ids.append(res.id)

    unique_docs = sorted(set(doc_names))
    return chunks, unique_docs, indexed_policy_ids


def load_manifest() -> dict[str, Any]:
    manifest_path = _store_dir() / MANIFEST_FILENAME
    if not manifest_path.exists():
        return {
            "index_ready": False,
            "embedding_model": get_settings().gemini_embedding_model,
            "dimension": 0,
            "chunk_count": 0,
            "document_count": 0,
            "documents": [],
            "indexed_at": None,
        }
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["index_ready"] = (_store_dir() / INDEX_FILENAME).exists() and (_store_dir() / METADATA_FILENAME).exists()
    return data


def build_or_refresh_index(db: Session) -> dict[str, Any]:
    """Ingest approved docs, deduplicate chunks, embed via Gemini, and persist FAISS index."""
    chunks, unique_docs, policy_ids = collect_approved_chunks(db)
    if not chunks:
        raise ValueError("No approved knowledge base documents or policy resources found to index.")

    texts_to_embed = [
        f"Document: {c['doc_name']}\nSection: {c['section']}\n{c['text']}"
        for c in chunks
    ]
    # Batch embed (max 64 per request)
    all_vectors: list[list[float]] = []
    batch_size = 64
    for i in range(0, len(texts_to_embed), batch_size):
        batch = texts_to_embed[i : i + batch_size]
        all_vectors.extend(embed_texts(batch, task_type="RETRIEVAL_DOCUMENT"))

    matrix = np.array(all_vectors, dtype="float32")
    faiss.normalize_L2(matrix)
    dim = int(matrix.shape[1])

    index = faiss.IndexFlatIP(dim)
    index.add(matrix)

    store = _store_dir()
    faiss.write_index(index, str(store / INDEX_FILENAME))
    (store / METADATA_FILENAME).write_text(json.dumps(chunks, indent=2), encoding="utf-8")

    manifest = {
        "index_ready": True,
        "vector_store": "FAISS IndexFlatIP (cosine similarity)",
        "embedding_model": get_settings().gemini_embedding_model,
        "dimension": dim,
        "chunk_count": len(chunks),
        "document_count": len(unique_docs),
        "documents": unique_docs,
        "indexed_at": datetime.now(timezone.utc).isoformat(),
    }
    (store / MANIFEST_FILENAME).write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Mark PolicyResource rows as indexed
    if policy_ids:
        for res in db.scalars(select(PolicyResource).where(PolicyResource.id.in_(policy_ids))).all():
            res.rag_indexed = True
        db.commit()

    logger.info("rag.indexed docs=%d chunks=%d dim=%d", len(unique_docs), len(chunks), dim)
    return manifest


def retrieve_relevant_chunks(
    query: str,
    *,
    department_scope: str | None = None,
    top_k: int = 5,
    min_score: float = 0.30,
) -> tuple[list[dict[str, Any]], bool]:
    """Semantic search against the local FAISS index.

    Returns (chunks, index_ready). Always treats retrieved text strictly as data.
    """
    store = _store_dir()
    index_path = store / INDEX_FILENAME
    meta_path = store / METADATA_FILENAME
    if not index_path.exists() or not meta_path.exists():
        return [], False

    index = faiss.read_index(str(index_path))
    chunks: list[dict[str, Any]] = json.loads(meta_path.read_text(encoding="utf-8"))

    query_vec = np.array(embed_texts([query], task_type="RETRIEVAL_QUERY"), dtype="float32")
    faiss.normalize_L2(query_vec)

    search_k = min(len(chunks), max(top_k * 3, 12))
    scores, indices = index.search(query_vec, search_k)

    results: list[dict[str, Any]] = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or idx >= len(chunks):
            continue
        if float(score) < min_score:
            continue
        item = chunks[idx]
        # Respect department scoping for employees (org-wide docs always allowed)
        if department_scope and item.get("department_scope") and item["department_scope"] != department_scope:
            continue
        results.append(
            {
                "chunk_id": item["chunk_id"],
                "doc_name": item["doc_name"],
                "section": item["section"],
                "source_path": item["source_path"],
                "category": item["category"],
                "department_scope": item.get("department_scope"),
                "score": round(float(score), 4),
                "text": item["text"],
                "policy_resource_id": item.get("policy_resource_id"),
            }
        )
        if len(results) >= top_k:
            break

    return results, True
