from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_upload_list_and_delete_pdf():
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF"
    files = [
        ("files", ("statement1.pdf", pdf_bytes, "application/pdf")),
        ("files", ("statement2.pdf", pdf_bytes, "application/pdf")),
    ]
    res = client.post("/api/documents/upload", files=files)
    assert res.status_code == 200
    data = res.json()
    assert len(data["uploaded"]) == 2
    assert data["errors"] == []

    doc_id = data["uploaded"][0]["id"]

    list_res = client.get("/api/documents")
    assert list_res.status_code == 200
    assert any(d["id"] == doc_id for d in list_res.json()["documents"])

    del_res = client.delete(f"/api/documents/{doc_id}")
    assert del_res.status_code == 200

    del_other = client.delete(f"/api/documents/{data['uploaded'][1]['id']}")
    assert del_other.status_code == 200


def test_reject_non_pdf():
    files = [("files", ("notes.txt", b"hello world", "text/plain"))]
    res = client.post("/api/documents/upload", files=files)
    assert res.status_code == 400
    assert "not a PDF" in res.json()["detail"]
