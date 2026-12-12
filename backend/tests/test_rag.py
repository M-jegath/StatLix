import fitz
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_rag_indexing_and_semantic_search():
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "Account Statement\n"
        "2025-01-14 UPI/DR/501498231/Rajesh Kumar 25000.00 0.00 145000.00\n"
        "Monthly rent payment for Bangalore office space.\n",
    )
    pdf_bytes = doc.tobytes()

    up_res = client.post(
        "/api/documents/upload",
        files=[("files", ("rag_stmt.pdf", pdf_bytes, "application/pdf"))],
    )
    doc_id = up_res.json()["uploaded"][0]["id"]
    client.post(f"/api/documents/{doc_id}/extract")

    search_res = client.get("/api/rag/search", params={"q": "Bangalore office rent", "top_k": 20})
    assert search_res.status_code == 200
    data = search_res.json()
    assert len(data["results"]) >= 1
    assert any(r["filename"] == "rag_stmt.pdf" for r in data["results"])
    assert data["results"][0]["page"] >= 1

    client.delete(f"/api/documents/{doc_id}")
