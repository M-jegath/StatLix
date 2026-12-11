from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_csv_and_xlsx_exports():
    csv_res = client.get("/api/exports/csv")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Date,Entity,Narration" in csv_res.text

    xlsx_res = client.get("/api/exports/xlsx")
    assert xlsx_res.status_code == 200
    assert "spreadsheetml" in xlsx_res.headers["content-type"]
    assert len(xlsx_res.content) > 0

    pdf_res = client.get("/api/exports/pdf", params={"tx_type": "credit"})
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")
