import re
from datetime import datetime, timedelta

from dateutil import parser as dtparser

KNOWN_HANDLES = {
    "ybl", "ibl", "axl", "okaxis", "okhdfcbank", "okicici", "oksbi", "paytm",
    "apl", "upi", "sbi", "hdfcbank", "icici", "axisbank", "kotak", "pnb",
    "boi", "barodampay", "cnrb", "idfcbank", "indus", "federal", "yesbank",
    "aubank", "rbl", "airtel", "jio", "postbank", "ikwik", "freecharge",
    "fbl", "unionbank", "okbizaxis", "pthdfc", "ptsbi", "ptyes", "pingpay",
    "slice", "jupiteraxis", "fam", "ezetap", "waaxis", "wahdfcbank", "wasbi",
    "pty", "ptybl", "ptys", "ptaxis", "jarunity",
}

# OCR removes spaces, so app names are matched without spaces
APPS = [
    ("googlepay", "Google Pay"), ("gpay", "Google Pay"), ("phonepe", "PhonePe"),
    ("paytm", "Paytm"), ("bhim", "BHIM"), ("amazonpay", "Amazon Pay"),
    ("mobikwik", "MobiKwik"), ("fampay", "FamPay"), ("paidwithfam", "FamPay"),
]
APP_BY_KEY = dict(APPS)
APP_BY_KEY["cred"] = "CRED"

CUR = r"(?:₹|¥|\?|Rs\.?|INR)"
BANK_WORDS = ("bank", "a/c", "account", "acct")

UTR_RE = re.compile(r"(?<!\d)(\d{12})(?!\d)")
ALT_ID_RE = re.compile(r"(?<![A-Za-z])T(\d{18,25})(?!\d)")
UPI_ID_RE = re.compile(r"[A-Za-z0-9._\-]{2,}@([A-Za-z]{2,30})\b")
APP_SUFFIX_RE = re.compile(r"on(googlepay|gpay|phonepe|paytm|bhim|amazonpay|cred|mobikwik)$")
PAYMENT_OF_RE = re.compile(
    rf"payment\s*of\s*{CUR}?\s*([\d,]+(?:\.\d{{1,2}})?)\s*"
    r"(?:completed|successful|successfully|done|received)",
    re.I,
)

MONTHS = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*"
DATE_RES = [
    re.compile(rf"(?<!\d)(?P<d>\d{{1,2}})\s*(?P<m>{MONTHS})\.?,?\s*(?P<y>\d{{4}})(?!\d)", re.I),
    re.compile(rf"(?P<m>{MONTHS})\.?\s*(?P<d>\d{{1,2}}),?\s*(?P<y>\d{{4}})(?!\d)", re.I),
]
NUM_DATE_RE = re.compile(r"(?<!\d)\d{1,2}[/-]\d{1,2}[/-]\d{2,4}(?!\d)")
MONTHS_STRICT = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|"
                 r"Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)(?![a-z])")
NO_YEAR_RE = re.compile(
    rf"(?<!\d)(?P<d>\d{{1,2}})\s*(?P<m>{MONTHS_STRICT})\.?,?(?!\s*\d{{4}})", re.I
)
TIME_RE = re.compile(r"(?<!\d)\d{1,2}:\d{2}(?::\d{2})?\s*(?:[AaPp][Mm])?")

BAD_STATUS = {
    "failed": ["failed", "failure", "declined", "unsuccessful"],
    "pending": ["pending", "processing", "in progress", "initiated"],
}
GOOD_WORDS = ["success", "completed", "paid to", "sent to", "payment done", "paid"]


def _as_amount(text):
    """Return a number if the whole line is an amount (with or without rupee sign)."""
    m = re.match(rf"^({CUR})?\s*([\d,]+(?:\.\d{{1,2}})?)$", text.strip(), re.I)
    if not m:
        return None
    num = m.group(2).replace(",", "")
    if not num or len(num.split(".")[0]) > 8:
        return None
    try:
        return float(num)
    except ValueError:
        return None


def _amount_candidates(body):
    """Lines that are only an amount. Skips digits that belong to a bank account."""
    out = []
    for i, l in enumerate(body):
        v = _as_amount(l["text"])
        if v is None:
            continue
        has_symbol = re.match(rf"^{CUR}", l["text"].strip(), re.I) is not None
        prev = body[i - 1]["text"].lower() if i > 0 else ""
        if not has_symbol and any(w in prev for w in BANK_WORDS):
            continue  # e.g. "State Bank of India" followed by "2280"
        out.append((l, v))
    return out


def _detect_app(text, lines):
    cleaned = UPI_ID_RE.sub(" ", text)  # UPI IDs like x@paytm must not decide the app
    flat = re.sub(r"\s+", "", cleaned.lower())
    for key, name in APPS:
        if key in flat:
            return name
    if any(re.sub(r"\W", "", l["text"].lower()) == "cred" for l in lines):
        return "CRED"
    return None


def _match_date(t):
    for r in DATE_RES:
        m = r.search(t)
        if m:
            return f"{m.group('d')} {m.group('m')} {m.group('y')}", False
    m = NUM_DATE_RE.search(t)
    if m:
        return m.group(0), False
    return None, False


def _match_day_month(t):
    m = NO_YEAR_RE.search(t)
    if m:
        return f"{m.group('d')} {m.group('m')}", True
    return None, False


def _find_datetime(lines):
    # first look for a full date; only if none exists, accept "14 May" (no year)
    for finder in (_match_date, _match_day_month):
        for l in lines:
            t = l["text"]
            date_text, assumed = finder(t)
            if not date_text:
                continue

            tm = TIME_RE.search(t)
            time_text = tm.group(0).strip() if tm else None
            if not time_text:
                for l2 in lines:
                    tm2 = TIME_RE.search(l2["text"])
                    if tm2 and re.search(r"[AaPp][Mm]", tm2.group(0)):
                        time_text = tm2.group(0).strip()
                        break
            try:
                dt = dtparser.parse(f"{date_text} {time_text or ''}".strip(),
                                    dayfirst=True, fuzzy=True)
                # no year shown: if that date would be in the future, it was last year
                if assumed and dt > datetime.now() + timedelta(days=1):
                    dt = dt.replace(year=dt.year - 1)
                return date_text, dt, bool(time_text), False, assumed
            except (ValueError, OverflowError):
                return date_text, None, False, True, assumed
    return None, None, False, False, False

STOP_RE = re.compile(
    r"@|^[.•·*+]|^\d|^(?:₹|¥|\?|rs\b|inr)|^from\s*:|^to\s*:"
    r"|upitransaction|googletransaction|^utr|ref\.?no|transactionid"
    r"|debited|bankingname|paid\s*in|transferdetails|completed|bank(?!im)",
    re.I,
)


def _clean_name(s):
    if not s:
        return None
    s = re.sub(r"\s*\(.*$", "", s)                # drop "(State Bank of India)"
    s = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s)    # MrGauravRastogi -> Mr Gaurav Rastogi
    s = re.sub(r"\s+", " ", s).strip(" :.-•·…")
    if sum(ch.isalpha() for ch in s) < 2:
        return None
    return s[:60]


def parse_names(lines, app=None):
    """Best-effort payer and receiver names. Returns (payer, receiver)."""
    texts = [l["text"].strip() for l in lines]
    payer = receiver = None

    def collect(i, first, extra):
        parts = [first] if first else []
        limit = extra + (1 if first else 0)
        j = i + 1
        while j < len(texts) and len(parts) < limit and not STOP_RE.search(texts[j]):
            parts.append(texts[j])
            j += 1
        return _clean_name(" ".join(parts))

    for i, t in enumerate(texts):
        m = re.match(r"^to\s*:\s*(.*)$", t, re.I)
        if m and receiver is None:
            receiver = collect(i, m.group(1), 2)
            continue
        m = re.match(r"^from\s*:\s*(.*)$", t, re.I)
        if m and payer is None:
            payer = collect(i, m.group(1), 0)
            continue
        if re.fullmatch(r"paid\s*to", t, re.I) and receiver is None:
            receiver = collect(i, None, 1)
            continue
        if app == "FamPay":
            m = re.match(r"^(.{2,}?)\s*paid$", t, re.I)
            if m and payer is None:
                payer = _clean_name(m.group(1))
                if receiver is None:
                    receiver = collect(i, None, 1)
    return payer, receiver

def _hero_amount(body):
    """Biggest numeric text on screen, for stylised receipts where the rupee sign is misread."""
    if len(body) < 5:
        return None
    heights = sorted(l["h"] for l in body)
    median = heights[len(heights) // 2]
    best = None
    for l in body:
        m = re.match(r"^[^\d\s]{0,3}\s*(\d{1,7}(?:,\d{3})*(?:\.\d{1,2})?)$", l["text"].strip())
        if m and l["h"] >= 1.2 * median:
            if best is None or l["h"] > best[0]:
                best = (l["h"], float(m.group(1).replace(",", "")))
    return best[1] if best else None

def parse_fields(lines: list) -> dict:
    text = "\n".join(l["text"] for l in lines)
    low = text.lower()

    # ignore the phone status bar (top 7% of the screen)
    body = [l for l in lines if l.get("ny", 1) >= 0.07]

    cands = _amount_candidates(body)
    amounts = {v for _, v in cands}
    for m in PAYMENT_OF_RE.finditer(text):
        amounts.add(float(m.group(1).replace(",", "")))
    amounts_all = sorted(amounts)

    # main amount: first line with a rupee sign, else the biggest number on screen
    amount = None
    for l, v in cands:
        if re.match(rf"^{CUR}", l["text"].strip(), re.I):
            amount = v
            break
    if amount is None and cands:
        amount = max(cands, key=lambda c: c[0]["h"])[1]
    if amount is None:
        m = PAYMENT_OF_RE.search(text)
        if m:
            amount = float(m.group(1).replace(",", ""))
    if amount is None:
        amount = _hero_amount(body)
        if amount is not None and not amounts_all:
            amounts_all = [amount]

    utr_m = UTR_RE.search(text)
    alt_m = ALT_ID_RE.search(text)

    txn_id_time = None
    if alt_m:
        try:
            txn_id_time = datetime.strptime(alt_m.group(1)[:12], "%y%m%d%H%M%S")
        except ValueError:
            pass

    status = "unknown"
    for key, words in BAD_STATUS.items():
        if any(w in low for w in words):
            status = key
            break
    if status == "unknown" and any(w in low for w in GOOD_WORDS):
        status = "success"

    upi_ids, seen, suffix_app = [], set(), None
    for m in UPI_ID_RE.finditer(text):
        raw = m.group(1).lower()
        sm = APP_SUFFIX_RE.search(raw)
        if sm and suffix_app is None:
            suffix_app = APP_BY_KEY.get(sm.group(1))
        handle = APP_SUFFIX_RE.sub("", raw)
        uid = f"{m.group(0).split('@')[0]}@{handle}"
        if uid not in seen:
            seen.add(uid)
            upi_ids.append({"id": uid, "handle": handle})

    date_text, dt, has_time, date_error, year_assumed = _find_datetime(lines)
    app_name = _detect_app(text, lines) or suffix_app
    payer_name, receiver_name = parse_names(lines, app_name)

    return {
        "amount": amount,
        "amounts_all": amounts_all,
        "utr": utr_m.group(1) if utr_m else None,
        "alt_txn_id": alt_m.group(0) if alt_m else None,
        "txn_id_time": txn_id_time,
        "status": status,
        "upi_ids": upi_ids,
        "app": app_name,
        "payer_name": payer_name,
        "receiver_name": receiver_name,
        "date_text": date_text,
        "datetime": dt,
        "has_time": has_time,
        "date_error": date_error,
        "year_assumed": year_assumed,
    }