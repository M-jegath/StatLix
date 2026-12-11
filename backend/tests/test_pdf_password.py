import fitz
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def _make_pdf_bytes(password: str | None = None) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Sample Bank Statement")
    if password:
        return doc.tobytes(
            encryption=fitz.PDF_ENCRYPT_AES_256,
            user_pw=password,
            owner_pw="owner-secret",
        )
    return doc.tobytes()


def test_encrypted_pdf_flow():
    enc_bytes = _make_pdf_bytes(password="secret123")
    res = client.post(
        "/api/documents/upload",
        files=[("files", ("encrypted_stmt.pdf", enc_bytes, "application/pdf"))],
    )
    assert res.status_code == 200
    doc = res.json()["uploaded"][0]
    assert doc["encrypted"] is True
    assert doc["status"] == "password_required"

    # Wrong password
    bad_res = client.post(
        f"/api/documents/{doc['id']}/unlock",
        json={"password": "wrong"},
    )
    assert bad_res.status_code == 401

    # Correct password
    ok_res = client.post(
        f"/api/documents/{doc['id']}/unlock",
        json={"password": "secret123"},
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["document"]["unlocked"] is True
    assert ok_res.json()["document"]["status"] == "uploaded"

    # Cleanup
    client.delete(f"/api/documents/{doc['id']}")
