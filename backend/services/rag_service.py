import hashlib
import json
import logging
from pathlib import Path
import re
from typing import Dict, List, Optional

logger = logging.getLogger("findoc.rag")

CHROMA_DIR = Path(__file__).resolve().parent.parent / "chroma_db"
CHROMA_DIR.mkdir(parents=True, exist_ok=True)
FALLBACK_STORE_PATH = CHROMA_DIR / "fallback_vectors.json"


def _embed_text(text: str) -> List[float]:
    vec = [0.0] * 64
    for token in re.findall(r"[a-z0-9]+", text.lower()):
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        idx = digest[0] % 64
        vec[idx] += 1.0
    norm = sum(v * v for v in vec) ** 0.5 or 1.0
    return [v / norm for v in vec]


def _cosine_distance(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return max(0.0, 1.0 - dot)


def _keyword_score(query: str, text: str) -> float:
    q_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))
    if not q_tokens:
        return 0.0
    t_tokens = set(re.findall(r"[a-z0-9]+", text.lower()))
    return len(q_tokens & t_tokens) / len(q_tokens)


_collection = None
try:
    import chromadb
    from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

    class LocalHashEmbeddingFunction(EmbeddingFunction):
        def __call__(self, input: Documents) -> Embeddings:
            return [_embed_text(t) for t in input]

    _client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    _collection = _client.get_or_create_collection(
        name="findoc_chunks",
        embedding_function=LocalHashEmbeddingFunction(),
    )
except Exception:
    _collection = None


def _load_fallback() -> List[Dict]:
    if not FALLBACK_STORE_PATH.exists():
        return []
    try:
        return json.loads(FALLBACK_STORE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save_fallback(items: List[Dict]) -> None:
    FALLBACK_STORE_PATH.write_text(json.dumps(items), encoding="utf-8")


def chunk_pages(
    pages: List[Dict],
    document_id: str,
    filename: str,
    statement_metadata: Optional[Dict] = None,
    max_lines_per_chunk: int = 12,
    overlap_lines: int = 2,
) -> List[Dict]:
    """Document-aware chunking: preserves complete transaction lines instead of splitting mid-record."""
    meta_extra = statement_metadata or {}
    chunks: List[Dict] = []

    for page_info in pages:
        raw_text = (page_info.get("text") or "").strip()
        page_num = int(page_info.get("page", 1))
        if not raw_text:
            continue

        lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
        chunk_type = "account_summary" if page_num == 1 else "transaction_page"

        start = 0
        chunk_idx = 0
        while start < len(lines):
            end = min(len(lines), start + max_lines_per_chunk)
            chunk_text = "\n".join(lines[start:end]).strip()
            if chunk_text:
                chunks.append(
                    {
                        "id": f"{document_id}_p{page_num}_c{chunk_idx}",
                        "text": chunk_text,
                        "metadata": {
                            "document_id": document_id,
                            "filename": filename,
                            "page": page_num,
                            "page_number": page_num,
                            "chunk_type": chunk_type if chunk_idx == 0 and page_num == 1 else "transaction_page",
                            "statement_period": str(meta_extra.get("statement_period", "")),
                            "account_identifier": str(meta_extra.get("account_identifier", "")),
                        },
                    }
                )
            chunk_idx += 1
            if end >= len(lines):
                break
            start = max(0, end - overlap_lines)

    return chunks


def index_document_pages(
    document_id: str,
    filename: str,
    pages: List[Dict],
    user_id: str = "default-user",
    statement_metadata: Optional[Dict] = None,
) -> int:
    delete_document_chunks(document_id)
    chunks = chunk_pages(
        pages,
        document_id=document_id,
        filename=filename,
        statement_metadata=statement_metadata,
    )
    if not chunks:
        return 0

    if _collection is not None:
        _collection.upsert(
            ids=[c["id"] for c in chunks],
            documents=[c["text"] for c in chunks],
            metadatas=[{**c["metadata"], "user_id": user_id} for c in chunks],
        )
    else:
        items = _load_fallback()
        for c in chunks:
            items.append(
                {
                    "id": c["id"],
                    "text": c["text"],
                    "embedding": _embed_text(c["text"]),
                    "metadata": {**c["metadata"], "user_id": user_id},
                }
            )
        _save_fallback(items)

    logger.info("Indexed %d chunks for document_id=%s filename=%s", len(chunks), document_id, filename)
    return len(chunks)


def search_chunks(
    query: str,
    top_k: int = 5,
    user_id: str = "default-user",
    min_score: float = 0.05,
) -> List[Dict]:
    """Hybrid retrieval combining semantic similarity and keyword overlap with deduplication."""
    if not query.strip():
        return []

    candidates: List[Dict] = []

    if _collection is not None:
        results = _collection.query(
            query_texts=[query],
            n_results=max(top_k * 3, 15),
            where={"user_id": user_id},
        )
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for text, meta, dist in zip(docs, metas, distances):
            sem_score = max(0.0, 1.0 - float(dist))
            kw_score = _keyword_score(query, text)
            hybrid_score = 0.6 * sem_score + 0.4 * kw_score
            candidates.append(
                {
                    "text": text,
                    "document_id": meta.get("document_id"),
                    "filename": meta.get("filename"),
                    "page": meta.get("page"),
                    "chunk_type": meta.get("chunk_type", "transaction_page"),
                    "distance": float(dist),
                    "score": round(hybrid_score, 4),
                }
            )
    else:
        q_emb = _embed_text(query)
        items = [
            it for it in _load_fallback()
            if it.get("metadata", {}).get("user_id") == user_id
        ]
        for it in items:
            dist = _cosine_distance(q_emb, it["embedding"])
            sem_score = max(0.0, 1.0 - dist)
            kw_score = _keyword_score(query, it["text"])
            hybrid_score = 0.6 * sem_score + 0.4 * kw_score
            meta = it["metadata"]
            candidates.append(
                {
                    "text": it["text"],
                    "document_id": meta.get("document_id"),
                    "filename": meta.get("filename"),
                    "page": meta.get("page"),
                    "chunk_type": meta.get("chunk_type", "transaction_page"),
                    "distance": float(dist),
                    "score": round(hybrid_score, 4),
                }
            )

    # Deduplicate and filter by relevance threshold
    seen_texts = set()
    filtered: List[Dict] = []
    candidates.sort(key=lambda x: x["score"], reverse=True)
    for c in candidates:
        if c["score"] < min_score:
            continue
        sig = c["text"][:120]
        if sig in seen_texts:
            continue
        seen_texts.add(sig)
        filtered.append(c)
        if len(filtered) >= top_k:
            break

    logger.info("RAG search query_len=%d hits=%d", len(query), len(filtered))
    return filtered


def delete_document_chunks(document_id: str) -> None:
    if _collection is not None:
        try:
            _collection.delete(where={"document_id": document_id})
        except Exception:
            pass
    else:
        items = [
            it for it in _load_fallback()
            if it.get("metadata", {}).get("document_id") != document_id
        ]
        _save_fallback(items)
