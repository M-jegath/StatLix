import asyncio
from services.llm_service import (
    build_grounded_prompt,
    generate_grounded_answer,
    redact_sensitive_text,
)


def test_redact_sensitive_account_numbers():
    raw = "Transfer from account 123456789012 to Rajesh"
    redacted = redact_sensitive_text(raw)
    assert "123456789012" not in redacted
    assert "****9012" in redacted


def test_grounded_fallback_without_api_key():
    evidence = [
        {"filename": "jan_stmt.pdf", "page": 1, "text": "UPI/DR/Rajesh 25000"},
    ]
    prompt = build_grounded_prompt("How much to Rajesh?", evidence)
    assert "jan_stmt.pdf" in prompt

    result = asyncio.run(generate_grounded_answer("How much to Rajesh?", evidence))
    assert result["used_llm"] is False
    assert result["sources"] == [{"filename": "jan_stmt.pdf", "page": 1}]
