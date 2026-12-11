import hashlib
import json
from pathlib import Path
from typing import Dict, List

CHROMA_DIR = Path(__file__).resolve().parent.parent / "chroma_db"
CHROMA_DIR.mkdir(parents=True, exist_ok=True)
FALLBACK_STORE_PATH = CHROMA_DIR / "fallback_vectors.json"


def _embed_text(text: str) -> List[float]:
    vec = [0.0] * 64
    for token in text.lower().split():
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        idx = digest[0] % 64
        vec[idx] += 1.0
    norm = sum(v * v for v in vec) ** 0.5 or 1.0
    return [v / norm for v in vec]


def _cosine_distance(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return max(0.0, 1.0 - dot)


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
    chunk_size: int = 500,
    overlap: int = 80,
) -> List[Dict]:
    chunks: List[Dict] = []
    for page_info in pages:
        text = (page_info.get("text") or "").strip()
        page_num = int(page_info.get("page", 1))
        if not text:
            continue

        start = 0
        chunk_idx = 0
        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    {
                        "id": f"{document_id}_p{page_num}_c{chunk_idx}",
                        "text": chunk_text,
                        "metadata": {
                            "document_id": document_id,
                            "filename": filename,
                            "page": page_num,
                        },
                    }
                )
            chunk_idx += 1
            if end >= len(text):
                break
            start = max(0, end - overlap)
    return chunks


def index_document_pages(
    document_id: str,
    filename: str,
    pages: List[Dict],
    user_id: str = "default-user",
) -> int:
    delete_document_chunks(document_id)
    chunks = chunk_pages(pages, document_id=document_id, filename=filename)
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
    return len(chunks)


def search_chunks(
    query: str,
    top_k: int = 5,
    user_id: str = "default-user",
) -> List[Dict]:
    if not query.strip():
        return []

    if _collection is not None:
        results = _collection.query(
            query_texts=[query],
            n_results=top_k,
            where={"user_id": user_id},
        )
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        return [
            {
                "text": text,
                "document_id": meta.get("document_id"),
                "filename": meta.get("filename"),
                "page": meta.get("page"),
                "distance": float(dist),
            }
            for text, meta, dist in zip(docs, metas, distances)
        ]

    q_emb = _embed_text(query)
    items = [
        it for it in _load_fallback()
        if it.get("metadata", {}).get("user_id") == user_id
    ]
    scored = []
    for it in items:
        dist = _cosine_distance(q_emb, it["embedding"])
        meta = it["metadata"]
        scored.append(
            {
                "text": it["text"],
                "document_id": meta.get("document_id"),
                "filename": meta.get("filename"),
                "page": meta.get("page"),
                "distance": float(dist),
            }
        )
    scored.sort(key=lambda x: x["distance"])
    return scored[:top_k]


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
