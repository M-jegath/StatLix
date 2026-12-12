import logging
import re
from typing import Dict, List
from sqlalchemy.orm import Session

from services.llm_service import generate_grounded_answer
from services.rag_service import search_chunks
from services.transaction_engine import get_transaction_summary, query_transactions

logger = logging.getLogger("findoc.qa")
_SESSION_MEMORY: Dict[str, List[Dict]] = {}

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
    "recent",
    "latest",
    "last",
    "newest",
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
    "recent", "latest", "last", "newest", "summarize", "summary",
    "january", "february", "march", "april", "may", "june", "july",
    "august", "september", "october", "november", "december",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "oct", "nov", "dec",
    "month", "highest", "lowest", "compare", "occurred", "entire", "whole", "year",
}

MONTH_NAME_TO_NUM = {
    "january": "01", "jan": "01",
    "february": "02", "feb": "02",
    "march": "03", "mar": "03",
    "april": "04", "apr": "04",
    "may": "05",
    "june": "06", "jun": "06",
    "july": "07", "jul": "07",
    "august": "08", "aug": "08",
    "september": "09", "sep": "09",
    "october": "10", "oct": "10",
    "november": "11", "nov": "11",
    "december": "12", "dec": "12",
}


def _extract_month_num(question: str) -> str | None:
    tokens = re.findall(r"[a-z]+", question.lower())
    for t in tokens:
        if t in MONTH_NAME_TO_NUM:
            return MONTH_NAME_TO_NUM[t]
    return None

MONTH_MAP = {
    "jan": "01", "feb": "02", "mar": "03", "apr": "04", "may": "05", "jun": "06",
    "jul": "07", "aug": "08", "sep": "09", "oct": "10", "nov": "11", "dec": "12",
}


def _norm_date(raw: str) -> str:
    s = (raw or "").strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        return s
    m = re.match(r"^(\d{1,2})[-\s]([A-Za-z]{3})[a-z]*[-\s](\d{2,4})$", s)
    if m:
        d, mon, y = m.group(1).zfill(2), MONTH_MAP.get(m.group(2).lower(), "00"), m.group(3)
        y = f"20{y}" if len(y) == 2 else y
        return f"{y}-{mon}-{d}"
    return s


def _extract_search_phrase(question: str) -> str | None:
    tokens = re.findall(r"[A-Za-z0-9]+", question.lower())
    keywords = [t for t in tokens if t not in STOP_WORDS and len(t) > 1 and not t.isdigit()]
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
    month_num = _extract_month_num(question)
    q_lower = question.lower()

    # Follow-up reference resolution (e.g. "Which of these were credits?")
    is_followup = any(p in q_lower for p in ("these", "those", "that transaction", "from above"))
    if is_followup and _SESSION_MEMORY.get(user_id):
        prev_txs = _SESSION_MEMORY[user_id]
        if "credit" in q_lower:
            prev_txs = [t for t in prev_txs if (t.get("credit") or 0) > 0]
        elif "debit" in q_lower:
            prev_txs = [t for t in prev_txs if (t.get("debit") or 0) > 0]
        for tx in prev_txs:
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
        _SESSION_MEMORY[user_id] = prev_txs

    if not evidence and route in ("sql", "hybrid"):
        sql_res = query_transactions(
            db=db,
            user_id=user_id,
            entity=entity_candidate,
            narration=search_phrase if not entity_candidate else None,
            min_amount=min_amount,
            limit=None if month_num else 200,
        )
        txs = sql_res["transactions"]
        if not txs and entity_candidate:
            txs = query_transactions(
                db=db, user_id=user_id, narration=entity_candidate, min_amount=min_amount, limit=200
            )["transactions"]
        if not txs and search_phrase:
            first_kw = search_phrase.split()[0]
            txs = query_transactions(
                db=db, user_id=user_id, narration=first_kw, min_amount=min_amount, limit=200
            )["transactions"]
        if not txs and min_amount is not None:
            txs = query_transactions(
                db=db, user_id=user_id, min_amount=min_amount, limit=200
            )["transactions"]
        if month_num:
            if not txs:
                txs = query_transactions(db=db, user_id=user_id, min_amount=min_amount, limit=None)["transactions"]
            txs = [t for t in txs if _norm_date(t.get("date", "")).split("-")[1:2] == [month_num]]
        if any(k in q_lower for k in ("recent", "latest", "last", "newest")):
            txs = sorted(txs, key=lambda t: _norm_date(t.get("date", "")), reverse=True)[:25]
        _SESSION_MEMORY[user_id] = txs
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
        if sql_summary and sql_summary.get("count", 0) > 0:
            net_cf = sql_summary["total_credit"] - sql_summary["total_debit"]
            evidence.insert(
                0,
                {
                    "source_file": "SQL_VERIFIED_SUMMARY",
                    "page": 1,
                    "text": (
                        f"Exact SQL Totals: count={sql_summary['count']}, "
                        f"total_credit=₹{sql_summary['total_credit']:,.2f}, "
                        f"total_debit=₹{sql_summary['total_debit']:,.2f}, "
                        f"net_cashflow=₹{net_cf:,.2f}"
                    ),
                },
            )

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
