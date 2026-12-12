from pathlib import Path
from typing import List
import uuid

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from services.document_service import document_store, validate_pdf_bytes
from services.hybrid_qa import _SESSION_MEMORY
from services.pdf_extractor import extract_pdf_data, extract_statement_metadata, is_bank_statement
from services.pdf_security import is_pdf_encrypted, verify_pdf_password
from services.rag_service import delete_document_chunks, index_document_pages
from services.transaction_engine import save_document_transactions

router = APIRouter(prefix="/api/documents", tags=["Documents"])


class UnlockRequest(BaseModel):
    password: str


class ExtractRequest(BaseModel):
    password: str | None = None


@router.get("")
async def list_documents(
    x_user_id: str = Header(default="default-user"),
    db: Session = Depends(get_db),
):
    db_docs = (
        db.query(DocumentModel)
        .filter(DocumentModel.user_id == x_user_id)
        .order_by(DocumentModel.uploaded_at.desc())
        .all()
    )
    docs_by_id = {
        d.id: {
            "id": d.id,
            "filename": d.filename,
            "size": d.size,
            "status": d.status,
            "encrypted": d.encrypted,
            "unlocked": True,
            "error": None,
            "uploaded_at": d.uploaded_at.isoformat() if d.uploaded_at else None,
        }
        for d in db_docs
    }
    for mem_doc in document_store.list_all(user_id=x_user_id):
        if mem_doc["id"] not in docs_by_id:
            docs_by_id[mem_doc["id"]] = mem_doc
    return {"documents": list(docs_by_id.values())}


@router.post("/upload")
async def upload_documents(
    files: List[UploadFile] = File(...),
    x_user_id: str = Header(default="default-user"),
):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    uploaded = []
    errors = []

    for upload in files:
        filename = Path(upload.filename or "unnamed.pdf").name
        content = await upload.read()
        validation_error = validate_pdf_bytes(filename, content)
        if validation_error:
            errors.append({"filename": filename, "error": validation_error})
            continue

        safe_name = f"{uuid.uuid4().hex}_{filename}"
        dest_path = settings.upload_dir / safe_name
        dest_path.write_bytes(content)

        encrypted = is_pdf_encrypted(dest_path)
        status = "password_required" if encrypted else "uploaded"

        doc = document_store.create(
            filename=filename,
            size=len(content),
            stored_path=dest_path,
            status=status,
            encrypted=encrypted,
            user_id=x_user_id,
        )
        uploaded.append(doc)

    if not uploaded and errors:
        raise HTTPException(status_code=400, detail=errors[0]["error"])

    return {"uploaded": uploaded, "errors": errors}


@router.post("/{doc_id}/unlock")
async def unlock_document(doc_id: str, payload: UnlockRequest):
    record = document_store.get(doc_id)
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")

    pdf_path = Path(record["stored_path"])
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="Stored PDF file not found.")

    if not verify_pdf_password(pdf_path, payload.password):
        raise HTTPException(status_code=401, detail="Incorrect PDF password.")

    updated = document_store.mark_unlocked(doc_id)
    return {"document": updated}


@router.post("/{doc_id}/extract")
async def extract_document(
    doc_id: str,
    payload: ExtractRequest | None = None,
    x_user_id: str = Header(default="default-user"),
    db: Session = Depends(get_db),
):
    record = document_store.get(doc_id)
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")

    pdf_path = Path(record["stored_path"])
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="Stored PDF file not found.")

    password = payload.password if payload else None
    try:
        result = extract_pdf_data(
            pdf_path=pdf_path,
            source_file=record["filename"],
            password=password,
        )
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc))

    if not is_bank_statement(result["pages"], result["transactions"]):
        record["status"] = "error"
        record["error"] = (
            "This PDF does not appear to be a valid bank e-statement. "
            "Please upload a bank statement containing transaction records."
        )
        raise HTTPException(status_code=422, detail=record["error"])

    record["transactions"] = result["transactions"]
    record["pages"] = result["pages"]
    record["status"] = "processed"
    save_document_transactions(
        db=db,
        document_id=doc_id,
        filename=record["filename"],
        size=record["size"],
        encrypted=record["encrypted"],
        transactions=result["transactions"],
        user_id=x_user_id,
    )
    stmt_meta = extract_statement_metadata(result["pages"])
    index_document_pages(
        document_id=doc_id,
        filename=record["filename"],
        pages=result["pages"],
        user_id=x_user_id,
        statement_metadata=stmt_meta,
    )
    return {
        "document_id": doc_id,
        "status": "processed",
        "page_count": len(result["pages"]),
        "transaction_count": len(result["transactions"]),
        "transactions": result["transactions"],
    }


@router.get("/{doc_id}/transactions")
async def get_document_transactions(doc_id: str):
    record = document_store.get(doc_id)
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"transactions": record.get("transactions", [])}


from models import Document as DocumentModel, Transaction as TransactionModel


@router.delete("/{doc_id}")
async def delete_document(doc_id: str, db: Session = Depends(get_db)):
    deleted_mem = document_store.delete(doc_id)
    tx_deleted = (
        db.query(TransactionModel).filter(TransactionModel.document_id == doc_id).delete()
    )
    doc_deleted = (
        db.query(DocumentModel).filter(DocumentModel.id == doc_id).delete()
    )
    db.commit()
    if not deleted_mem and not doc_deleted and not tx_deleted:
        raise HTTPException(status_code=404, detail="Document not found.")
    delete_document_chunks(doc_id)
    _SESSION_MEMORY.clear()
    return {"status": "deleted", "id": doc_id}
