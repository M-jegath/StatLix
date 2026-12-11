from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import get_db
from services.hybrid_qa import answer_question

router = APIRouter(prefix="/api/qa", tags=["QA"])


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1)


@router.post("/ask")
async def ask_question(payload: AskRequest, db: Session = Depends(get_db)):
    return await answer_question(db=db, question=payload.question)
