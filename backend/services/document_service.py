from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
import uuid

from config import settings


class DocumentStore:
    """In-memory metadata store for uploaded documents (backed by PostgreSQL in Phase 6)."""

    def __init__(self) -> None:
        self._docs: Dict[str, dict] = {}

    def create(
        self,
        filename: str,
        size: int,
        stored_path: Path,
        status: str = "uploaded",
        encrypted: bool = False,
        user_id: str = "default-user",
    ) -> dict:
        doc_id = f"doc-{uuid.uuid4().hex[:12]}"
        record = {
            "id": doc_id,
            "user_id": user_id,
            "filename": filename,
            "size": size,
            "status": status,
            "encrypted": encrypted,
            "unlocked": not encrypted,
            "error": None,
            "stored_path": str(stored_path),
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
        }
        self._docs[doc_id] = record
        return self._public_view(record)

    def mark_unlocked(self, doc_id: str) -> Optional[dict]:
        record = self._docs.get(doc_id)
        if not record:
            return None
        record["unlocked"] = True
        record["status"] = "uploaded"
        record["error"] = None
        return self._public_view(record)

    def list_all(self, user_id: Optional[str] = None) -> List[dict]:
        items = list(self._docs.values())
        if user_id is not None:
            items = [r for r in items if r.get("user_id") == user_id]
        return [self._public_view(r) for r in reversed(items)]

    def get(self, doc_id: str) -> Optional[dict]:
        return self._docs.get(doc_id)

    def delete(self, doc_id: str) -> bool:
        record = self._docs.pop(doc_id, None)
        if not record:
            return False
        path = Path(record["stored_path"])
        if path.exists():
            path.unlink()
        return True

    @staticmethod
    def _public_view(record: dict) -> dict:
        return {k: v for k, v in record.items() if k != "stored_path"}


document_store = DocumentStore()


def validate_pdf_bytes(filename: str, content: bytes) -> Optional[str]:
    if not filename.lower().endswith(".pdf"):
        return f"'{filename}' is not a PDF file."
    if len(content) == 0:
        return f"'{filename}' is empty."
    if len(content) > settings.max_file_size_bytes:
        max_mb = settings.max_file_size_bytes // (1024 * 1024)
        return f"'{filename}' exceeds the {max_mb} MB size limit."
    if not content.startswith(b"%PDF-"):
        return f"'{filename}' does not have a valid PDF header."
    return None
