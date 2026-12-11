import fitz
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_extract_transactions_with_provenance():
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
        files=[("files", ("sample_stmt.pdf", pdf_bytes, "application/pdf"))],
    )
    assert up_res.status_code == 200
    doc_id = up_res.json()["uploaded"][0]["id"]

    ext_res = client.post(f"/api/documents/{doc_id}/extract")
    assert ext_res.status_code == 200
    data = ext_res.json()
    assert data["status"] == "processed"
    assert data["transaction_count"] == 2
    assert data["transactions"][0]["source_file"] == "sample_stmt.pdf"
    assert data["transactions"][0]["page"] == 1
    assert data["transactions"][0]["debit"] == 25000.0
    assert data["transactions"][1]["credit"] == 95000.0

    client.delete(f"/api/documents/{doc_id}")
