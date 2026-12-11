import re
from typing import Dict, List
from sqlalchemy.orm import Session

from services.llm_service import generate_grounded_answer
from services.rag_service import search_chunks
from services.transaction_engine import get_transaction_summary, query_transactions

SQL_KEYWORDS = (
    "total",
    "sum",
    "how much",
    "count",
    "above",
    "over",
    "greater than",
    "between",
    "credit",
    "debit",
    "transactions",
)
RAG_KEYWORDS = ("why", "purpose", "explain", "mention", "rent", "description", "context", "note")


def classify_question(question: str) -> str:
    q = question.lower()
    has_sql = any(k in q for k in SQL_KEYWORDS)
    has_rag = any(k in q for k in RAG_KEYWORDS)
    if has_sql and has_rag:
        return "hybrid"
    if has_sql:
        return "sql"
    return "rag"


STOP_WORDS = {
    "a", "an", "the", "of", "for", "to", "from", "in", "on", "with", "and", "or",
    "show", "list", "find", "give", "me", "all", "what", "are", "is", "was",
    "transactions", "transaction", "total", "sum", "count", "how", "much",
    "many", "above", "over", "under", "below", "between", "involving",
    "credit", "debit", "credits", "debits", "amount", "amounts", "details",
}


def _extract_search_phrase(question: str) -> str | None:
    tokens = re.findall(r"[A-Za-z0-9]+", question.lower())
    keywords = [t for t in tokens if t not in STOP_WORDS and len(t) > 1]
    if not keywords:
        return None
    return " ".join(keywords[:4])


def _extract_entity_candidate(question: str) -> str | None:
    match = re.search(r"(?:to|from|involving|for)\s+([A-Za-z][A-Za-z\s]{1,30})", question, re.IGNORECASE)
    if match:
        return match.group(1).strip().rstrip("?.!")
    return None


def _extract_min_amount(question: str) -> float | None:
    match = re.search(r"(?:above|over|greater than)\s*[₹$]?\s*([\d,]+(?:\.\d+)?)", question, re.IGNORECASE)
    if match:
        return float(match.group(1).replace(",", ""))
    return None


async def answer_question(
    db: Session,
    question: str,
    user_id: str = "default-user",
) -> Dict:
    route = classify_question(question)
    evidence: List[Dict] = []
    sql_summary: Dict | None = None

    entity_candidate = _extract_entity_candidate(question)
    min_amount = _extract_min_amount(question)
    search_phrase = _extract_search_phrase(question)

    if route in ("sql", "hybrid"):
        sql_res = query_transactions(
            db=db,
            user_id=user_id,
            entity=entity_candidate,
            narration=search_phrase if not entity_candidate else None,
            min_amount=min_amount,
            limit=200,
        )
        txs = sql_res["transactions"]
        if not txs and search_phrase:
            # Fallback to broader single-keyword match if full phrase didn't match
            first_kw = search_phrase.split()[0]
            txs = query_transactions(
                db=db, user_id=user_id, narration=first_kw, min_amount=min_amount, limit=200
            )["transactions"]
        for tx in txs:
            evidence.append(
                {
                    "source_file": tx["source_file"],
                    "page": tx["page"],
                    "text": (
                        f"{tx['date']} | {tx['entity']} | {tx['narration']} | "
                        f"debit={tx['debit']} credit={tx['credit']} balance={tx['balance']}"
                    ),
                }
            )
        sql_summary = get_transaction_summary(db=db, user_id=user_id)

    if route in ("rag", "hybrid") or not evidence:
        rag_hits = search_chunks(query=question, top_k=5, user_id=user_id)
        evidence.extend(rag_hits)

    if not evidence:
        return {
            "route": route,
            "answer": "I could not find enough evidence in your uploaded statements to answer that.",
            "sources": [],
            "sql_summary": sql_summary,
            "used_llm": False,
        }

    llm_result = await generate_grounded_answer(question=question, evidence_items=evidence)
    return {
        "route": route,
        "answer": llm_result["answer"],
        "sources": llm_result["sources"],
        "sql_summary": sql_summary,
        "used_llm": llm_result["used_llm"],
    }
