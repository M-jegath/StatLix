from typing import Dict, List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from models import Document, Transaction


def save_document_transactions(
    db: Session,
    document_id: str,
    filename: str,
    size: int,
    encrypted: bool,
    transactions: List[Dict],
    user_id: str = "default-user",
) -> int:
    doc_row = db.query(Document).filter(Document.id == document_id).first()
    if not doc_row:
        doc_row = Document(
            id=document_id,
            user_id=user_id,
            filename=filename,
            size=size,
            status="processed",
            encrypted=encrypted,
        )
        db.add(doc_row)
    else:
        doc_row.status = "processed"
        db.query(Transaction).filter(Transaction.document_id == document_id).delete()

    for tx in transactions:
        db.add(
            Transaction(
                document_id=document_id,
                user_id=user_id,
                date=tx["date"],
                narration=tx["narration"],
                entity=tx.get("entity") or "",
                debit=float(tx.get("debit") or 0.0),
                credit=float(tx.get("credit") or 0.0),
                balance=float(tx.get("balance") or 0.0),
                source_file=tx["source_file"],
                page=int(tx["page"]),
                uncertain=bool(tx.get("uncertain", False)),
            )
        )
    db.commit()
    return len(transactions)


def query_transactions(
    db: Session,
    user_id: str = "default-user",
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    entity: Optional[str] = None,
    narration: Optional[str] = None,
    tx_type: Optional[str] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    source_file: Optional[str] = None,
    limit: Optional[int] = None,
    offset: int = 0,
) -> Dict:
    q = db.query(Transaction).filter(Transaction.user_id == user_id)

    if date_from:
        q = q.filter(Transaction.date >= date_from)
    if date_to:
        q = q.filter(Transaction.date <= date_to)
    if entity:
        q = q.filter(Transaction.entity.ilike(f"%{entity}%"))
    if narration:
        q = q.filter(Transaction.narration.ilike(f"%{narration}%"))
    if source_file:
        q = q.filter(Transaction.source_file == source_file)
    if tx_type == "credit":
        q = q.filter(Transaction.credit > 0)
    elif tx_type == "debit":
        q = q.filter(Transaction.debit > 0)
    if min_amount is not None:
        q = q.filter((Transaction.debit >= min_amount) | (Transaction.credit >= min_amount))
    if max_amount is not None:
        q = q.filter((Transaction.debit <= max_amount) & (Transaction.credit <= max_amount))

    total = q.count()
    ordered = q.order_by(Transaction.date.asc(), Transaction.id.asc()).offset(offset)
    rows = ordered.limit(limit).all() if limit and limit > 0 else ordered.all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "transactions": [
            {
                "id": r.id,
                "document_id": r.document_id,
                "date": r.date,
                "entity": r.entity,
                "narration": r.narration,
                "debit": r.debit,
                "credit": r.credit,
                "balance": r.balance,
                "source_file": r.source_file,
                "page": r.page,
                "uncertain": r.uncertain,
            }
            for r in rows
        ],
    }


def get_transaction_summary(db: Session, user_id: str = "default-user") -> Dict:
    totals = (
        db.query(
            func.count(Transaction.id),
            func.coalesce(func.sum(Transaction.credit), 0.0),
            func.coalesce(func.sum(Transaction.debit), 0.0),
        )
        .filter(Transaction.user_id == user_id)
        .first()
    )

    entity_rows = (
        db.query(
            Transaction.entity,
            func.count(Transaction.id),
            func.coalesce(func.sum(Transaction.credit), 0.0),
            func.coalesce(func.sum(Transaction.debit), 0.0),
        )
        .filter(Transaction.user_id == user_id, Transaction.entity != "")
        .group_by(Transaction.entity)
        .all()
    )

    return {
        "count": totals[0] or 0,
        "total_credit": float(totals[1] or 0.0),
        "total_debit": float(totals[2] or 0.0),
        "by_entity": [
            {
                "entity": row[0],
                "count": row[1],
                "total_credit": float(row[2]),
                "total_debit": float(row[3]),
            }
            for row in entity_rows
        ],
    }
