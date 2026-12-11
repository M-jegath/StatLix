import fitz
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_sql_transactions_filter_and_summary():
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "2025-01-14 UPI/DR/501498231/Rajesh Kumar 25000.00 0.00 145000.00\n"
        "2025-02-03 NEFT CR-Acme Corp 0.00 95000.00 240000.00\n",
    )
    pdf_bytes = doc.tobytes()

    up_res = client.post(
        "/api/documents/upload",
        files=[("files", ("sql_stmt.pdf", pdf_bytes, "application/pdf"))],
    )
    doc_id = up_res.json()["uploaded"][0]["id"]
    client.post(f"/api/documents/{doc_id}/extract")

    res = client.get("/api/transactions", params={"entity": "Rajesh"})
    assert res.status_code == 200
    data = res.json()
    assert data["total"] >= 1
    assert any("Rajesh" in tx["entity"] for tx in data["transactions"])

    sum_res = client.get("/api/transactions/summary")
    assert sum_res.status_code == 200
    summary = sum_res.json()
    assert summary["total_debit"] >= 25000.0
    assert summary["total_credit"] >= 95000.0

    client.delete(f"/api/documents/{doc_id}")
