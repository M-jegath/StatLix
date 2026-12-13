import re
from typing import Dict

BANK_IDENTIFIERS = {
    "UBIN", "HDFC", "ICIC", "SBIN", "SBI", "KVBL", "KVB", "AXIS", "UTIB",
    "CNRB", "IOBA", "BARB", "YESB", "KKBK", "IDIB", "PUNB", "BKID", "MAHB",
    "CBIN", "IBKL", "INDB", "FDRL", "RATN", "SCBL", "HSBC", "CITI", "DBSS",
    "KARB", "TMBL", "CIUB", "SYNB", "ALLA", "CORP", "VIJB", "ANDB", "ORBC",
    "UBI", "BOI", "BOB", "PNB", "IOB", "CANB", "AIRP", "PYTM", "JIOP",
}

TX_TYPE_TOKENS = {"UPI", "DR", "CR", "NEFT", "IMPS", "RTGS", "ACH", "ATM", "POS", "SB"}
TIME_RE = re.compile(r"^\d{2}:\d{2}:\d{2}$")
IFSC_RE = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")


def _is_non_entity_token(token: str) -> bool:
    t = token.strip()
    if not t:
        return True
    upper = t.upper()
    if upper in TX_TYPE_TOKENS or upper in BANK_IDENTIFIERS:
        return True
    if t.isdigit() or TIME_RE.match(t) or IFSC_RE.match(upper):
        return True
    if re.fullmatch(r"[\d.,]+", t):
        return True
    return False


def parse_narration(narration: str) -> Dict:
    """
    Parse bank narration into normalized counterparty, transaction type,
    reference number, bank identifier, confidence, and verification status.
    """
    raw = (narration or "").strip()
    if not raw:
        return {
            "transaction_type": "",
            "reference_number": "",
            "counterparty_name": "Unknown",
            "bank_identifier": "",
            "extraction_method": "empty",
            "confidence": 0.0,
            "verification_status": "Unknown",
        }

    # 1. KVB / Standard hyphen-separated UPI format:
    #    UPI-CR-600854415063-BHARATHKUMAR-UBIN-1683220100
    kvb_match = re.match(
        r"^(UPI)[-/](CR|DR)[-/](\d{6,20})[-/]([^-/]+)(?:[-/]([A-Z]{3,6}))?",
        raw,
        re.IGNORECASE,
    )
    if kvb_match:
        tx_type = f"{kvb_match.group(1).upper()}-{kvb_match.group(2).upper()}"
        ref_no = kvb_match.group(3)
        candidate = kvb_match.group(4).strip()
        bank_id = (kvb_match.group(5) or "").upper()
        if bank_id and bank_id not in BANK_IDENTIFIERS and not bank_id.isalpha():
            bank_id = ""

        if not _is_non_entity_token(candidate):
            return {
                "transaction_type": tx_type,
                "reference_number": ref_no,
                "counterparty_name": candidate,
                "bank_identifier": bank_id,
                "extraction_method": "kvb_upi",
                "confidence": 0.95,
                "verification_status": "Confirmed",
            }

    # 2. Generic / slash-or-hyphen-separated parser (forward scan, skipping bank/ref tokens)
    parts = [p.strip() for p in re.split(r"[/\-]", raw) if p.strip()]
    tx_type = ""
    if len(parts) >= 2 and parts[0].upper() in TX_TYPE_TOKENS and parts[1].upper() in {"CR", "DR"}:
        tx_type = f"{parts[0].upper()}-{parts[1].upper()}"
    elif parts and parts[0].upper() in TX_TYPE_TOKENS:
        tx_type = parts[0].upper()

    bank_id = next((p.upper() for p in parts if p.upper() in BANK_IDENTIFIERS), "")
    ref_no = next((p for p in parts if p.isdigit() and len(p) >= 6), "")

    for part in parts:
        if not _is_non_entity_token(part):
            return {
                "transaction_type": tx_type,
                "reference_number": ref_no,
                "counterparty_name": part,
                "bank_identifier": bank_id,
                "extraction_method": "generic_token",
                "confidence": 0.75,
                "verification_status": "Needs Review" if len(part) < 3 else "Confirmed",
            }

    return {
        "transaction_type": tx_type,
        "reference_number": ref_no,
        "counterparty_name": "Unknown",
        "bank_identifier": bank_id,
        "extraction_method": "fallback",
        "confidence": 0.0,
        "verification_status": "Unknown",
    }
