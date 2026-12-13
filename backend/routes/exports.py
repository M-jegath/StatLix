import csv
from datetime import datetime, timezone
from io import BytesIO, StringIO
import re
from typing import List, Optional
import fitz
from fastapi import APIRouter, Depends, Header, Query
from fastapi.responses import Response
from openpyxl import Workbook
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from services.llm_service import redact_sensitive_text
from services.transaction_engine import query_transactions

router = APIRouter(prefix="/api/exports", tags=["Exports"])

HEADERS = ["Date", "Entity", "Narration", "Debit", "Credit", "Balance", "Source PDF", "Page"]

_MONTH_MAP = {
    "jan": "01", "feb": "02", "mar": "03", "apr": "04", "may": "05", "jun": "06",
    "jul": "07", "aug": "08", "sep": "09", "oct": "10", "nov": "11", "dec": "12",
}
_TIME_RE = re.compile(r"\b(\d{2}:\d{2}:\d{2})\b")


def _sort_key_asc(tx: dict):
    raw_date = str(tx.get("date") or "").strip()
    iso = raw_date
    m_mon = re.match(r"^(\d{1,2})[-\s]([A-Za-z]{3})[a-z]*[-\s](\d{2,4})$", raw_date)
    if m_mon:
        mon = _MONTH_MAP.get(m_mon.group(2).lower(), "00")
        yr = f"20{m_mon.group(3)}" if len(m_mon.group(3)) == 2 else m_mon.group(3)
        iso = f"{yr}-{mon}-{m_mon.group(1).zfill(2)}"
    else:
        m_dmy = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})$", raw_date)
        if m_dmy:
            yr = f"20{m_dmy.group(3)}" if len(m_dmy.group(3)) == 2 else m_dmy.group(3)
            iso = f"{yr}-{m_dmy.group(2).zfill(2)}-{m_dmy.group(1).zfill(2)}"

    text = f"{tx.get('narration') or ''} {tx.get('entity') or ''}"
    tm = _TIME_RE.search(text)
    t_str = tm.group(1) if tm else "00:00:00"
    return (iso, t_str, int(tx.get("id") or 0))


@router.get("/csv")
async def export_csv(
    x_user_id: str = Header(default="default-user"),
    db: Session = Depends(get_db),
):
    data = query_transactions(db=db, user_id=x_user_id, limit=500, offset=0)
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(HEADERS)
    for tx in data["transactions"]:
        writer.writerow([
            tx["date"],
            tx["entity"] or "",
            redact_sensitive_text(tx["narration"]),
            tx["debit"],
            tx["credit"],
            tx["balance"],
            tx["source_file"],
            tx["page"],
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=findoc-transactions.csv"},
    )


@router.get("/xlsx")
async def export_xlsx(
    x_user_id: str = Header(default="default-user"),
    db: Session = Depends(get_db),
):
    data = query_transactions(db=db, user_id=x_user_id, limit=500, offset=0)
    wb = Workbook()
    ws = wb.active
    ws.title = "Transactions"
    ws.append(HEADERS)
    for tx in data["transactions"]:
        ws.append([
            tx["date"],
            tx["entity"] or "",
            redact_sensitive_text(tx["narration"]),
            tx["debit"],
            tx["credit"],
            tx["balance"],
            tx["source_file"],
            tx["page"],
        ])
    out = BytesIO()
    wb.save(out)
    return Response(
        content=out.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=findoc-transactions.xlsx"},
    )


@router.get("/pdf")
async def export_pdf(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    entity: Optional[str] = None,
    narration: Optional[str] = None,
    tx_type: Optional[str] = Query(default=None, pattern="^(credit|debit)$"),
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    source_file: Optional[str] = None,
    x_user_id: str = Header(default="default-user"),
    db: Session = Depends(get_db),
):
    data = query_transactions(
        db=db,
        user_id=x_user_id,
        date_from=date_from,
        date_to=date_to,
        entity=entity,
        narration=narration,
        tx_type=tx_type,
        min_amount=min_amount,
        max_amount=max_amount,
        source_file=source_file,
        limit=1000,
        offset=0,
    )
    txs = data["transactions"]
    total_credit = sum(tx["credit"] or 0.0 for tx in txs)
    total_debit = sum(tx["debit"] or 0.0 for tx in txs)

    pdf = fitz.open()
    page_w, page_h = 842, 595  # Landscape A4
    margin = 36
    col_x = [margin, 110, 210, 445, 520, 595, 675, 806]
    col_titles = ["Date", "Entity", "Narration", "Debit", "Credit", "Balance", "Source"]

    def _new_page(is_first: bool = False):
        page = pdf.new_page(width=page_w, height=page_h)
        y = margin
        if is_first:
            # Navy header banner
            page.draw_rect(
                fitz.Rect(margin, y, page_w - margin, y + 34),
                color=(0.04, 0.08, 0.15),
                fill=(0.04, 0.08, 0.15),
            )
            page.insert_text(
                (margin + 12, y + 22),
                "FinDoc AI  |  Filtered Transactions Report",
                fontsize=14,
                fontname="helv",
                color=(1, 1, 1),
            )
            y += 42
            ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            page.draw_rect(
                fitz.Rect(margin, y, page_w - margin, y + 22),
                color=(0.88, 0.91, 0.94),
                fill=(0.96, 0.98, 0.99),
            )
            page.insert_text(
                (margin + 10, y + 14),
                f"Generated: {ts}    |    Rows: {len(txs)}    |    Total Credit: {total_credit:,.2f}    |    Total Debit: {total_debit:,.2f}",
                fontsize=9,
                fontname="helv",
                color=(0.1, 0.15, 0.25),
            )
            y += 28
        # Table header
        page.draw_rect(
            fitz.Rect(margin, y, page_w - margin, y + 22),
            color=(0.05, 0.58, 0.53),
            fill=(0.05, 0.58, 0.53),
        )
        for idx, title in enumerate(col_titles):
            page.insert_text((col_x[idx] + 6, y + 15), title, fontsize=8.5, fontname="helv", color=(1, 1, 1))
        return page, y + 22

    page, y = _new_page(is_first=True)
    row_h = 19

    for row_idx, tx in enumerate(txs):
        if y + row_h > page_h - margin:
            page, y = _new_page(is_first=False)

        fill_color = (0.97, 0.98, 0.99) if row_idx % 2 == 1 else (1, 1, 1)
        page.draw_rect(
            fitz.Rect(margin, y, page_w - margin, y + row_h),
            color=(0.85, 0.88, 0.91),
            fill=fill_color,
            width=0.5,
        )
        cells = [
            str(tx["date"])[:12],
            str(tx["entity"] or "-")[:16],
            redact_sensitive_text(str(tx["narration"]))[:38],
            f"{tx['debit']:,.2f}" if tx["debit"] else "-",
            f"{tx['credit']:,.2f}" if tx["credit"] else "-",
            f"{tx['balance']:,.2f}",
            f"{str(tx['source_file'])[:16]} (p.{tx['page']})",
        ]
        for idx, val in enumerate(cells):
            page.insert_text((col_x[idx] + 6, y + 13), val, fontsize=8, fontname="helv", color=(0.1, 0.14, 0.2))
        y += row_h

    pdf_bytes = pdf.tobytes()
    pdf.close()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=findoc-filtered-transactions.pdf"},
    )


class PdfExportRequest(BaseModel):
    transactions: List[dict]


@router.post("/pdf")
async def export_filtered_pdf(payload: PdfExportRequest):
    txs = sorted(payload.transactions, key=_sort_key_asc)
    total_credit = sum(float(tx.get("credit") or 0.0) for tx in txs)
    total_debit = sum(float(tx.get("debit") or 0.0) for tx in txs)

    pdf = fitz.open()
    page_w, page_h = 842, 595
    margin = 36
    col_x = [margin, 110, 210, 445, 520, 595, 675, 806]
    col_titles = ["Date", "Entity", "Narration", "Debit", "Credit", "Balance", "Source"]

    def _new_page(is_first: bool = False):
        page = pdf.new_page(width=page_w, height=page_h)
        y = margin
        if is_first:
            page.draw_rect(
                fitz.Rect(margin, y, page_w - margin, y + 34),
                color=(0.13, 0.11, 0.27),
                fill=(0.13, 0.11, 0.27),
            )
            page.insert_text(
                (margin + 12, y + 22),
                "Statlix  |  Filtered Transactions Report",
                fontsize=14,
                fontname="helv",
                color=(1, 1, 1),
            )
            y += 42
            ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            page.draw_rect(
                fitz.Rect(margin, y, page_w - margin, y + 22),
                color=(0.73, 0.66, 1.0),
                fill=(0.96, 0.96, 1.0),
            )
            page.insert_text(
                (margin + 10, y + 14),
                f"Generated: {ts}    |    Rows: {len(txs)}    |    Total Credit: {total_credit:,.2f}    |    Total Debit: {total_debit:,.2f}",
                fontsize=9,
                fontname="helv",
                color=(0.13, 0.11, 0.27),
            )
            y += 28
        page.draw_rect(
            fitz.Rect(margin, y, page_w - margin, y + 22),
            color=(0.39, 0.36, 0.86),
            fill=(0.39, 0.36, 0.86),
        )
        for idx, title in enumerate(col_titles):
            page.insert_text((col_x[idx] + 6, y + 15), title, fontsize=8.5, fontname="helv", color=(1, 1, 1))
        return page, y + 22

    page, y = _new_page(is_first=True)
    row_h = 19

    for row_idx, tx in enumerate(txs):
        if y + row_h > page_h - margin:
            page, y = _new_page(is_first=False)

        fill_color = (0.97, 0.98, 0.99) if row_idx % 2 == 1 else (1, 1, 1)
        page.draw_rect(
            fitz.Rect(margin, y, page_w - margin, y + row_h),
            color=(0.85, 0.88, 0.91),
            fill=fill_color,
            width=0.5,
        )
        debit = float(tx.get("debit") or 0.0)
        credit = float(tx.get("credit") or 0.0)
        balance = float(tx.get("balance") or 0.0)
        src = tx.get("source_file") or tx.get("sourceFile") or ""
        cells = [
            str(tx.get("date", ""))[:12],
            str(tx.get("entity") or "-")[:16],
            redact_sensitive_text(str(tx.get("narration") or ""))[:38],
            f"{debit:,.2f}" if debit else "-",
            f"{credit:,.2f}" if credit else "-",
            f"{balance:,.2f}",
            f"{str(src)[:16]} (p.{tx.get('page', 1)})",
        ]
        for idx, val in enumerate(cells):
            page.insert_text((col_x[idx] + 6, y + 13), val, fontsize=8, fontname="helv", color=(0.1, 0.14, 0.2))
        y += row_h

    pdf_bytes = pdf.tobytes()
    pdf.close()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=findoc-filtered-transactions.pdf"},
    )
