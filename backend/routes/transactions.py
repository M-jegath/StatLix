from typing import Optional
from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.orm import Session

from database import get_db
from services.transaction_engine import get_transaction_summary, query_transactions

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])


@router.get("")
async def list_transactions(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    entity: Optional[str] = None,
    narration: Optional[str] = None,
    tx_type: Optional[str] = Query(default=None, pattern="^(credit|debit)$"),
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    source_file: Optional[str] = None,
    limit: Optional[int] = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
    x_user_id: str = Header(default="default-user"),
    db: Session = Depends(get_db),
):
    return query_transactions(
        db=db,
        user_id=x_user_id,
        date_from=date_from,
        date_to=date_to,
        entity=entity,
        narration=narration,
        tx_type=tx_type,
        min_amount=min_amount,
        max_amount=max_amount,
        source_file=source_file,
        limit=limit,
        offset=offset,
    )


@router.get("/summary")
async def transaction_summary(
    x_user_id: str = Header(default="default-user"),
    db: Session = Depends(get_db),
):
    return get_transaction_summary(db=db, user_id=x_user_id)
