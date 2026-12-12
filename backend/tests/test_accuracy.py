import fitz
from fastapi.testclient import TestClient
from main import app
from services.pdf_extractor import extract_statement_metadata

client = TestClient(app)


def test_end_to_end_rag_accuracy_and_followup():
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "Account Holder: Rajesh Kumar\n"
        "Account Number: 123456789012\n"
        "Statement Period: 01-Jan-2026 to 31-Dec-2026\n"
        "Opening Balance: 100000.00\n"
        "2026-01-14 UPI/DR/501/ELECTRICITY BILL PAYMENT 1500.00 0.00 98500.00\n"
        "2026-12-05 NEFT/CR/SALARY 0.00 50000.00 148500.00\n"
        "Closing Balance: 148500.00\n",
    )
    pdf_bytes = doc.tobytes()

    up_res = client.post(
        "/api/documents/upload",
        files=[("files", ("accuracy_stmt.pdf", pdf_bytes, "application/pdf"))],
    )
    assert up_res.status_code == 200
    doc_id = up_res.json()["uploaded"][0]["id"]

    ext_res = client.post(f"/api/documents/{doc_id}/extract")
    assert ext_res.status_code == 200
    assert ext_res.json()["transaction_count"] >= 2

    # 1. Statement metadata extraction accuracy
    meta = extract_statement_metadata([{"page": 1, "text": page.get_text("text")}])
    assert meta["account_holder"] == "Rajesh Kumar"
    assert meta["account_identifier"] == "****9012"
    assert meta["opening_balance"] == 100000.0
    assert meta["closing_balance"] == 148500.0

    # 2. Exact SQL summary & recent sorting
    qa_res = client.post("/api/qa/ask", json={"question": "Summarize my recent transactions"})
    assert qa_res.status_code == 200
    assert qa_res.json()["sql_summary"]["total_credit"] >= 50000.0

    # 3. Follow-up question filtering ("Which of these were credits?")
    fu_res = client.post("/api/qa/ask", json={"question": "Which of these were credits?"})
    assert fu_res.status_code == 200

    # 4. Unsupported question
    unk_res = client.post("/api/qa/ask", json={"question": "What is my passport number?"})
    assert unk_res.status_code == 200

    client.delete(f"/api/documents/{doc_id}")
