from datetime import datetime, timedelta

from PIL import ImageOps

from src.screenshot.forensics import ela, exif_info, image_hash, load_image, quality_info
from src.screenshot.ocr import run_ocr
from src.screenshot.parser import KNOWN_HANDLES, parse_fields

PENALTY = {"fail": 1.0, "warn": 0.5, "pass": 0.0, "info": 0.0}


def _check(name, status, detail, weight=0):
    return {"name": name, "status": status, "detail": detail, "weight": weight}


def verify_screenshot(file_bytes: bytes, use_history: bool = False, user_id=None, source: str = "upload") -> dict:
    img = load_image(file_bytes)
    meta = exif_info(img)
    img = ImageOps.exif_transpose(img)
    q = quality_info(img)
    ph = image_hash(img)
    lines = run_ocr(img)
    f = parse_fields(lines)
    checks = []

    # 0. does it even look like a payment screenshot
    signals = sum([
        f["amount"] is not None,
        f["status"] != "unknown",
        bool(f["utr"] or f["alt_txn_id"]),
        bool(f["upi_ids"]),
        f["app"] is not None,
        f["datetime"] is not None,
    ])
    looks_like_payment = signals >= 2
    if looks_like_payment:
        checks.append(_check("Looks like a payment screenshot", "pass",
                             f"{signals} payment signals found (amount, status, ID, app, date...)"))
    else:
        checks.append(_check("Looks like a payment screenshot", "fail",
                             "This does not look like a UPI payment screenshot.", 60))

    # 1. readable text
    if len(lines) < 5:
        checks.append(_check("Readable payment text", "fail",
                             "Very little text found. Image may be blurry or empty.", 30))
    else:
        checks.append(_check("Readable payment text", "pass", f"{len(lines)} text lines read"))

    # 2. status
    if f["status"] in ("failed", "pending"):
        checks.append(_check("Payment status", "fail",
                             f"Screenshot shows '{f['status']}': the payment is not completed.", 35))
    elif f["status"] == "success":
        checks.append(_check("Payment status", "pass", "Shows a success status"))
    else:
        checks.append(_check("Payment status", "warn", "No clear success status found", 12))

    # 3. amount
    if f["amount"] is None:
        checks.append(_check("Amount", "warn", "Could not read the amount", 8))
    else:
        checks.append(_check("Amount", "pass", f"Amount read as ₹{f['amount']:,.2f}"))
    if len(f["amounts_all"]) > 1:
        vals = ", ".join(f"₹{a:,.2f}" for a in f["amounts_all"])
        checks.append(_check("Amount consistency", "fail",
                             f"Different amounts in the same screenshot ({vals}). A classic sign of editing.", 30))
    elif len(f["amounts_all"]) == 1:
        checks.append(_check("Amount consistency", "pass", "Amount is the same everywhere it appears"))

    # 4. transaction reference
    if f["utr"]:
        checks.append(_check("UTR / reference number", "pass", f"12-digit reference found: {f['utr']}"))
    elif f["alt_txn_id"]:
        checks.append(_check("UTR / reference number", "pass", f"Transaction ID found: {f['alt_txn_id']}"))
    else:
        checks.append(_check("UTR / reference number", "fail",
                             "No UTR / transaction ID found. Genuine receipts always show one.", 25))

    # 5. date and time
    if f["datetime"] is not None:
        if f.get("year_assumed"):
            shown = (f"{f['datetime']:%d %b, %I:%M %p}" if f["has_time"]
                     else f"{f['datetime']:%d %b}") + " (year not shown)"
        else:
            shown = (f"{f['datetime']:%d %b %Y, %I:%M %p}" if f["has_time"]
                     else f"{f['datetime']:%d %b %Y}")
        if f["datetime"] > datetime.now() + timedelta(minutes=5):
            checks.append(_check("Date and time", "fail", f"Date/time is in the future: {shown}", 30))
        else:
            checks.append(_check("Date and time", "pass", shown))
    elif f["date_error"]:
        checks.append(_check("Date and time", "warn", f"Could not make sense of date '{f['date_text']}'", 10))
    else:
        checks.append(_check("Date and time", "warn", "No date found", 10))

    # 5b. time hidden inside the PhonePe-style transaction ID vs time shown
    if f["txn_id_time"] and f["datetime"] and f["has_time"]:
        gap = abs((f["txn_id_time"] - f["datetime"]).total_seconds()) / 60
        if gap <= 3:
            checks.append(_check("Transaction ID time", "pass",
                                 "Time inside the transaction ID matches the time shown"))
        else:
            checks.append(_check("Transaction ID time", "warn",
                                 f"ID says {f['txn_id_time']:%d %b %Y, %I:%M %p} but screenshot shows "
                                 f"{f['datetime']:%d %b %Y, %I:%M %p}", 30))

    # 6. UPI ID handle
    if f["upi_ids"]:
        unknown = [u["id"] for u in f["upi_ids"] if u["handle"] not in KNOWN_HANDLES]
        if unknown:
            checks.append(_check("UPI ID format", "warn", f"Unrecognised UPI handle: {', '.join(unknown)}", 8))
        else:
            checks.append(_check("UPI ID format", "pass", f"Valid-looking UPI ID: {f['upi_ids'][0]['id']}"))
    else:
        checks.append(_check("UPI ID format", "info", "No UPI ID visible"))

    # 7. metadata
    if meta["edited"]:
        checks.append(_check("Image metadata", "fail",
                             f"Image was saved by editing software: {meta['software']}", 35))
    elif meta["has_exif"]:
        checks.append(_check("Image metadata", "pass", "No editing software tag"))
    else:
        checks.append(_check("Image metadata", "info", "No metadata (normal for screenshots)"))

    # 8. image shape and OCR quality
    if source == "camera":
        checks.append(_check("Photo of a screen", "info",
                             "This is a camera photo of a screen. Text checks still work, but "
                             "image-editing checks are less reliable than on a real screenshot."))
    elif q["width"] < 350 or not (1.2 <= q["aspect"] <= 4.0):
        checks.append(_check("Image shape", "warn",
                             f"{q['width']}x{q['height']}: unusual for a phone screenshot (cropped or low quality)", 5))
    avg_conf = sum(l["conf"] for l in lines) / len(lines) if lines else 0
    if lines and avg_conf < 0.85:
        checks.append(_check("Text clarity", "warn", f"OCR confidence is low ({avg_conf:.0%})", 5))

    # 9. history: has this UTR / image been checked before?
    if use_history:
        from src import db

        all_utr = db.find_by_utr(f["utr"]) if f["utr"] else []
        all_img = db.find_by_phash(ph)
        # same screenshot template with a different UTR is a different payment
        all_img = [p for p in all_img
                   if not f["utr"] or not p["utr"] or p["utr"] == f["utr"]]

        same_utr = [p for p in all_utr if p["user_id"] == user_id]
        same_img = [p for p in all_img if p["user_id"] == user_id]
        other_utr = [p for p in all_utr if p["user_id"] != user_id]
        other_img = [p for p in all_img if p["user_id"] != user_id]

        # your own records: the first check of a UTR is the reference copy
        anchor = same_utr[0] if same_utr else None

        amount_changed = (
            anchor is not None and anchor["amount"] is not None and f["amount"] is not None
            and abs(anchor["amount"] - f["amount"]) > 0.01
        )
        amount_unreadable = anchor is not None and f["amount"] is None
        date_changed = False
        if anchor is not None and anchor.get("txn_time") and f["datetime"] is not None:
            try:
                date_changed = (datetime.fromisoformat(anchor["txn_time"]).date()
                                != f["datetime"].date())
            except ValueError:
                pass

        if amount_changed:
            checks.append(_check(
                "Reused UTR with different details", "fail",
                f"This UTR was first checked on {anchor['created_at'][:16]} with amount "
                f"₹{anchor['amount']:,.2f}, but now shows ₹{f['amount']:,.2f}. "
                "Strong sign of an edited copy.", 60))
        if date_changed:
            checks.append(_check(
                "Reused UTR with different date", "fail",
                f"This UTR was first checked with date "
                f"{datetime.fromisoformat(anchor['txn_time']):%d %b %Y}, but now shows "
                f"{f['datetime']:%d %b %Y}.", 50))
        if amount_unreadable:
            was = (f"₹{anchor['amount']:,.2f}" if anchor["amount"] is not None
                   else "an amount that could not be read")
            checks.append(_check(
                "Cannot confirm amount", "warn",
                f"This UTR was seen before with {was}, but the amount in this screenshot "
                "could not be read, so it cannot be compared.", 50))

        own_flagged = amount_changed or date_changed or amount_unreadable
        if not own_flagged and (same_utr or same_img):
            p = (same_utr or same_img)[0]
            checks.append(_check(
                "Screenshot reuse", "warn",
                f"You already checked this same payment on {p['created_at'][:16]}. "
                "A payment should be used only once.", 20))

        # other users' records: used only for the warning, never shown
        if other_utr or other_img:
            ref = (other_utr or other_img)[0]
            differs = (ref["amount"] is not None and f["amount"] is not None
                       and abs(ref["amount"] - f["amount"]) > 0.01)
            if differs:
                checks.append(_check(
                    "Receipt seen elsewhere", "fail",
                    "Another user already checked this reference number with a different amount. "
                    "One of the two screenshots is not genuine.", 60))
            else:
                checks.append(_check(
                    "Receipt seen elsewhere", "warn",
                    "This payment was already checked by another user. "
                    "A payment should be used only once, so this may be a reused screenshot.", 60))

        if not (own_flagged or same_utr or same_img or other_utr or other_img):
            checks.append(_check("Screenshot reuse", "pass", "Not seen before"))

    # 10. ELA is a visual aid only
    checks.append(_check("Edit heatmap (ELA)", "info", "Heatmap generated: bright patches can hint at edited areas"))

    score = 100 - sum(c["weight"] * PENALTY[c["status"]] for c in checks)
    score = int(round(max(0, min(100, score))))

    if not looks_like_payment:
        verdict = "NOT A PAYMENT SCREENSHOT"
    elif score >= 75:
        verdict = "NO MAJOR RED FLAGS"
    elif score >= 45:
        verdict = "SUSPICIOUS"
    else:
        verdict = "HIGH RISK OF FAKE / TAMPERED"

    return {
        "score": score,
        "verdict": verdict,
        "checks": checks,
        "fields": f,
        "meta": meta,
        "phash": ph,
        "ela_image": ela(img),
        "ocr_lines": lines,
    }


if __name__ == "__main__":
    import sys

    from src import db

    path = sys.argv[1]
    use_history = "--history" in sys.argv
    with open(path, "rb") as fh:
        res = verify_screenshot(fh.read(), use_history=use_history, user_id=0)
    if use_history:
        db.log_screenshot(res, path, user_id=0)

    print(f"\nTrust score: {res['score']}/100  ->  {res['verdict']}\n")
    for c in res["checks"]:
        print(f"[{c['status'].upper():4}] {c['name']}: {c['detail']}")
