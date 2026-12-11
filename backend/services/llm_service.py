import re
from typing import Dict, List
import httpx

from config import settings

ACCOUNT_NUMBER_RE = re.compile(r"\b\d{10,18}\b")


def redact_sensitive_text(text: str) -> str:
    """Mask long account/card numbers before sending context to external LLMs."""
    return ACCOUNT_NUMBER_RE.sub(lambda m: f"****{m.group(0)[-4:]}", text)


def build_grounded_prompt(question: str, evidence_items: List[Dict]) -> str:
    lines = [
        "You are FinDoc AI. Answer ONLY using the provided evidence.",
        "Present the result cleanly and concisely.",
        "Use a Markdown table when showing totals, comparisons, or multiple transactions.",
        "Do NOT include bracketed reference numbers like [1] or 【1】, and do NOT list page numbers unless the user specifically asks for pages.",
        "If evidence is insufficient, say so clearly.",
        "",
        "Evidence:",
    ]
    total_chars = 0
    for idx, item in enumerate(evidence_items[:40], start=1):
        source = item.get("source_file") or item.get("filename") or "unknown.pdf"
        page = item.get("page", "?")
        content = redact_sensitive_text(str(item.get("text") or item.get("summary") or ""))[:220]
        entry = f"[{idx}] ({source}, p.{page}): {content}"
        if total_chars + len(entry) > 12000:
            break
        lines.append(entry)
        total_chars += len(entry)

    lines.append("")
    lines.append(f"Question: {redact_sensitive_text(question)}")
    return "\n".join(lines)


async def generate_grounded_answer(question: str, evidence_items: List[Dict]) -> Dict:
    if not evidence_items:
        return {
            "answer": "I could not find enough evidence in your uploaded statements to answer that.",
            "used_llm": False,
            "sources": [],
        }

    sources = []
    seen = set()
    for item in evidence_items:
        fname = item.get("source_file") or item.get("filename") or "unknown.pdf"
        page = item.get("page", 1)
        key = (fname, page)
        if key not in seen:
            seen.add(key)
            sources.append({"filename": fname, "page": page})

    if not settings.groq_api_key:
        snippets = [
            f"- {s['filename']} (p.{s['page']})" for s in sources[:5]
        ]
        return {
            "answer": (
                "Based on the retrieved statement records (Groq API key not configured, "
                "showing grounded evidence summary):\n" + "\n".join(snippets)
            ),
            "used_llm": False,
            "sources": sources,
        }

    prompt = build_grounded_prompt(question, evidence_items)
    headers = {
        "Authorization": f"Bearer {settings.groq_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.groq_model,
        "messages": [
            {"role": "system", "content": "You are a precise financial document assistant."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1,
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            res = await client.post(settings.groq_api_url, headers=headers, json=payload)
            if res.status_code == 429:
                return {
                    "answer": "Groq API rate limit reached. Please try again shortly.",
                    "used_llm": False,
                    "sources": sources,
                }
            res.raise_for_status()
            data = res.json()
            content = data["choices"][0]["message"]["content"]
            content = re.sub(r"[【\[]\d+[】\]]", "", content).strip()
            return {"answer": content, "used_llm": True, "sources": sources}
    except Exception as exc:
        return {
            "answer": f"Unable to reach Groq API ({exc}). Showing grounded sources only.",
            "used_llm": False,
            "sources": sources,
        }
