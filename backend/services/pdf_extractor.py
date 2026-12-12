from io import BytesIO
from pathlib import Path
import re
from typing import Dict, List, Optional

import fitz  # PyMuPDF
import pdfplumber
from PIL import Image
import pytesseract

DATE_PATTERN = re.compile(
    r"(\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}[-\s](?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[-\s]\d{2,4})",
    re.IGNORECASE,
)
AMOUNT_PATTERN = re.compile(r"(?<!\d)(?:\d{1,3}(?:,\d{2,3})+|\d+)\.\d{2}(?!\d)")


def _parse_amount(raw: str) -> float:
    cleaned = raw.replace(",", "").strip()
    if not cleaned:
        return 0.0
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def _extract_entity(narration: str) -> str:
    # Heuristic: take last meaningful segment after '/' or '-'
    parts = [p.strip() for p in re.split(r"[/\-]", narration) if p.strip()]
    for part in reversed(parts):
        if not part.isdigit() and part.upper() not in {"UPI", "DR", "CR", "NEFT", "IMPS"}:
            return part
    return ""


def _ocr_page(page: fitz.Page) -> str:
    try:
        pix = page.get_pixmap(dpi=200)
        img = Image.open(BytesIO(pix.tobytes("png")))
        return pytesseract.image_to_string(img)
    except Exception:
        return ""


def parse_transactions_from_text(
    text: str, source_file: str, page_number: int
) -> List[Dict]:
    transactions: List[Dict] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        date_match = DATE_PATTERN.search(line)
        if not date_match:
            continue

        date_str = date_match.group(1)
        rest = line[date_match.end():].strip()
        amounts = AMOUNT_PATTERN.findall(rest)

        debit = 0.0
        credit = 0.0
        balance = 0.0
        uncertain = False

        if len(amounts) >= 3:
            debit = _parse_amount(amounts[-3])
            credit = _parse_amount(amounts[-2])
            balance = _parse_amount(amounts[-1])
        elif len(amounts) == 2:
            amt = _parse_amount(amounts[-2])
            balance = _parse_amount(amounts[-1])
            if "CR" in rest.upper() or "CREDIT" in rest.upper():
                credit = amt
            else:
                debit = amt
        else:
            uncertain = True

        narration = re.sub(r"(\s+[\d,]+(?:\.\d{1,2})?)+$", "", rest).strip() or rest
        entity = _extract_entity(narration)

        transactions.append(
            {
                "date": date_str,
                "narration": narration,
                "entity": entity,
                "debit": debit,
                "credit": credit,
                "balance": balance,
                "source_file": source_file,
                "page": page_number,
                "uncertain": uncertain,
            }
        )
    return transactions


def extract_pdf_data(
    pdf_path: Path, source_file: str, password: Optional[str] = None
) -> Dict:
    pages_text: List[Dict] = []
    all_transactions: List[Dict] = []
    table_tx_by_page: Dict[int, List[Dict]] = {}

    # 1. Try pdfplumber table extraction first (preserves multi-column rows cleanly)
    try:
        with pdfplumber.open(pdf_path, password=password or "") as plumber_pdf:
            for idx, p_page in enumerate(plumber_pdf.pages, start=1):
                tables = p_page.extract_tables() or []
                for table in tables:
                    for row in table:
                        row_text = " ".join(
                            str(cell or "").replace("\n", " ").strip() for cell in row
                        ).strip()
                        if DATE_PATTERN.search(row_text):
                            parsed = parse_transactions_from_text(
                                row_text, source_file=source_file, page_number=idx
                            )
                            table_tx_by_page.setdefault(idx, []).extend(parsed)
    except Exception:
        pass

    # 2. Extract page text via PyMuPDF (with OCR fallback) and use line parsing
    #    only on pages where pdfplumber did not already extract table rows.
    with fitz.open(pdf_path) as doc:
        if doc.needs_pass:
            if not password or not doc.authenticate(password):
                raise ValueError("Invalid or missing PDF password.")

        for idx, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            used_ocr = False
            if len(text) < 20:
                ocr_text = _ocr_page(page).strip()
                if ocr_text:
                    text = ocr_text
                    used_ocr = True

            pages_text.append(
                {
                    "page": idx,
                    "text": text,
                    "used_ocr": used_ocr,
                }
            )
            if idx in table_tx_by_page and table_tx_by_page[idx]:
                all_transactions.extend(table_tx_by_page[idx])
            else:
                all_transactions.extend(
                    parse_transactions_from_text(
                        text, source_file=source_file, page_number=idx
                    )
                )

    return {
        "pages": pages_text,
        "transactions": all_transactions,
    }


STATEMENT_KEYWORDS = (
    "statement",
    "account",
    "balance",
    "debit",
    "credit",
    "transaction",
    "withdrawal",
    "deposit",
    "upi",
    "neft",
    "imps",
    "ifsc",
)


def extract_statement_metadata(pages_text: List[Dict]) -> Dict:
    """Extract account holder, masked account number, statement period, and opening/closing balances."""
    combined = "\n".join((p.get("text") or "") for p in pages_text[:2])
    holder_match = re.search(
        r"(?:Account\s*(?:Holder|Name)|Customer\s*Name|Name)\s*[:\-]\s*([A-Za-z][A-Za-z \.]{2,50})",
        combined,
        re.IGNORECASE,
    )
    acc_match = re.search(
        r"(?:Account\s*(?:No|Number|#)|A/C\s*No)\s*[:\-\.]?\s*([X\*\d]{6,18})",
        combined,
        re.IGNORECASE,
    )
    period_match = re.search(
        r"(?:Statement\s*Period|Period|From)\s*[:\-]\s*([^\n]{6,50})",
        combined,
        re.IGNORECASE,
    )
    open_match = re.search(
        r"(?:Opening\s*Balance)\s*[:\-]?\s*[₹$]?\s*([\d,]+\.\d{2})",
        combined,
        re.IGNORECASE,
    )
    close_match = re.search(
        r"(?:Closing\s*Balance)\s*[:\-]?\s*[₹$]?\s*([\d,]+\.\d{2})",
        "\n".join((p.get("text") or "") for p in pages_text[-2:]),
        re.IGNORECASE,
    )

    raw_acc = acc_match.group(1).strip() if acc_match else ""
    masked_acc = f"****{raw_acc[-4:]}" if len(raw_acc) >= 4 else raw_acc

    return {
        "account_holder": holder_match.group(1).strip() if holder_match else "",
        "account_identifier": masked_acc,
        "statement_period": period_match.group(1).strip() if period_match else "",
        "opening_balance": _parse_amount(open_match.group(1)) if open_match else None,
        "closing_balance": _parse_amount(close_match.group(1)) if close_match else None,
    }


def is_bank_statement(pages_text: List[Dict], transactions: List[Dict]) -> bool:
    """Verify that the PDF looks like a bank e-statement with transaction records."""
    if not transactions:
        return False
    combined = " ".join((p.get("text") or "").lower() for p in pages_text)
    hits = sum(1 for kw in STATEMENT_KEYWORDS if kw in combined)
    return hits >= 2
