import fitz
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_hybrid_qa_routing_and_sources():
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
        files=[("files", ("hybrid_stmt.pdf", pdf_bytes, "application/pdf"))],
    )
    doc_id = up_res.json()["uploaded"][0]["id"]
    client.post(f"/api/documents/{doc_id}/extract")

    # SQL-routed question
    sql_res = client.post("/api/qa/ask", json={"question": "How much was transferred to Rajesh?"})
    assert sql_res.status_code == 200
    assert sql_res.json()["route"] == "sql"
    assert len(sql_res.json()["sources"]) >= 1

    # RAG-routed question
    rag_res = client.post("/api/qa/ask", json={"question": "Explain the Bangalore office rent note"})
    assert rag_res.status_code == 200
    assert rag_res.json()["route"] == "rag"
    assert len(rag_res.json()["sources"]) >= 1

    client.delete(f"/api/documents/{doc_id}")
