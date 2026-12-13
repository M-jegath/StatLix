import fitz
from services.narration_parser import parse_narration
from services.pdf_extractor import parse_transactions_from_text


def test_kvb_bharathkumar_transactions():
    t1 = parse_narration("UPI-CR-600854415063-BHARATHKUMAR-UBIN-1683220100")
    assert t1["transaction_type"] == "UPI-CR"
    assert t1["reference_number"] == "600854415063"
    assert t1["counterparty_name"] == "BHARATHKUMAR"
    assert t1["bank_identifier"] == "UBIN"
    assert t1["verification_status"] == "Confirmed"

    t2 = parse_narration("UPI-CR-000467583127-BHARATHKUMAR-UBIN-1683220100")
    assert t2["counterparty_name"] == "BHARATHKUMAR"
    assert t2["bank_identifier"] == "UBIN"
    assert t2["verification_status"] == "Confirmed"

    sample_text = (
        "08-JAN-2026 UPI-CR-600854415063-BHARATHKUMAR-UBIN-1683220100 0.00 10.00 100.00\n"
        "30-JAN-2026 UPI-CR-000467583127-BHARATHKUMAR-UBIN-1683220100 0.00 100.00 200.00\n"
    )
    rows = parse_transactions_from_text(sample_text, source_file="kvb.pdf", page_number=2)
    assert len(rows) == 2
    assert rows[0]["entity"] == "BHARATHKUMAR"
    assert rows[0]["credit"] == 10.0
    assert rows[1]["entity"] == "BHARATHKUMAR"
    assert rows[1]["credit"] == 100.0
    assert sum(r["credit"] for r in rows) == 110.0


def test_other_individuals_and_bank_only_narrations():
    dr = parse_narration("UPI-DR-657964366753-KONGU-YESB-123456")
    assert dr["transaction_type"] == "UPI-DR"
    assert dr["counterparty_name"] == "KONGU"
    assert dr["bank_identifier"] == "YESB"

    bank_only = parse_narration("UPI-DR-1234567890-HDFC-SBI")
    assert bank_only["counterparty_name"] == "Unknown"
    assert bank_only["verification_status"] == "Unknown"

    empty = parse_narration("")
    assert empty["counterparty_name"] == "Unknown"
