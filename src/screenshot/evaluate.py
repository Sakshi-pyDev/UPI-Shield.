"""
Batch-test the screenshot verifier on a folder of screenshots.

Name the files so the label is visible:
  real...             -> genuine payment screenshot  (real1.png, gpay_real_2.png)
  edited... / fake... -> edited or fake payment screenshot
  random... / other...-> not a payment screenshot
Run:  python -m src.screenshot.evaluate
"""
from pathlib import Path

import pandas as pd

from src import db
from src.screenshot.forensics import load_image
from src.screenshot.verifier import verify_screenshot

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data" / "test_screenshots"
OUT = ROOT / "reports" / "screenshot_eval.csv"
TEMP_DB = ROOT / "data" / "_eval.db"
EXTS = {".png", ".jpg", ".jpeg", ".webp"}
ORDER = {"real": 0, "fake": 1, "other": 2, "unknown": 3}


def parse_name(path: Path):
    stem = path.stem.lower()
    if "real" in stem:
        label = "real"
    elif "edit" in stem or "fake" in stem:
        label = "fake"
    elif "random" in stem or "other" in stem:
        label = "other"
    else:
        label = "unknown"
    parts = stem.split("_")
    skip = ("real", "edited", "fake", "random", "other")
    app = parts[0] if len(parts) >= 2 and parts[0] not in skip else "auto"
    return app, label


def is_correct(label: str, verdict: str) -> bool:
    if label == "real":
        return verdict == "NO MAJOR RED FLAGS"
    if label == "fake":
        return verdict != "NO MAJOR RED FLAGS"
    if label == "other":
        return verdict == "NOT A PAYMENT SCREENSHOT"
    return False


def main():
    if not FOLDER.exists():
        print("Folder not found:", FOLDER)
        return
    files = [p for p in FOLDER.iterdir()
             if p.suffix.lower() in EXTS and not p.stem.lower().startswith("ela_")]
    if not files:
        print("No screenshots found in", FOLDER)
        return
    files.sort(key=lambda p: (ORDER[parse_name(p)[1]], p.name))

    # use a throw-away database so your real history is untouched
    if TEMP_DB.exists():
        TEMP_DB.unlink()
    real_db_path = db.DB_PATH
    db.DB_PATH = TEMP_DB
    db.init_db()

    rows = []
    ocr_text = {}
    try:
        for i, p in enumerate(files, 1):
            app, label = parse_name(p)
            print(f"[{i}/{len(files)}] {p.name}")
            data = p.read_bytes()
            img = load_image(data)

            plain = verify_screenshot(data, use_history=False)
            hist = verify_screenshot(data, use_history=True, user_id=1)
            rec_id = db.log_screenshot(hist, p.name, user_id=1)
            if label == "real":  # simulates the user confirming it in the bank app
                db.mark_verified(rec_id, user_id=1)

            f = plain["fields"]
            ocr_text[p.name] = [l["text"] for l in plain["ocr_lines"]]
            rows.append({
                "file": p.name,
                "app": app if app != "auto" else (f["app"] or "unknown"),
                "label": label,
                "size": f"{img.width}x{img.height}",
                "amount": f["amount"],
                "all_amounts": f["amounts_all"],
                "ref": f["utr"] or f["alt_txn_id"] or "-",
                "date": f["datetime"].strftime("%d %b %Y %H:%M") if f["datetime"] else "-",
                "score_rules": plain["score"],
                "verdict_rules": plain["verdict"],
                "score_history": hist["score"],
                "verdict_history": hist["verdict"],
                "flags": "; ".join(c["name"] for c in hist["checks"]
                                   if c["status"] in ("fail", "warn")),
            })
    finally:
        db.DB_PATH = real_db_path
        if TEMP_DB.exists():
            TEMP_DB.unlink()

    df = pd.DataFrame(rows)
    df["ok_rules"] = [is_correct(l, v) for l, v in zip(df["label"], df["verdict_rules"])]
    df["ok_history"] = [is_correct(l, v) for l, v in zip(df["label"], df["verdict_history"])]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)

    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 90)

    unknown = df[df["label"] == "unknown"]
    if len(unknown):
        print("\nSkipped (file name needs real / edited / random in it):", ", ".join(unknown["file"]))
    known = df[df["label"] != "unknown"]

    print("\n=== Correct results by label ===")
    summary = known.groupby("label").agg(
        screenshots=("file", "count"),
        correct_rules_only=("ok_rules", "sum"),
        correct_with_history=("ok_history", "sum"),
    )
    print(summary.to_string())

    real = known[known["label"] == "real"]
    if len(real):
        print("\n=== Genuine payments by app (false alarms should be 0) ===")
        per_app = real.groupby("app").agg(
            real_screenshots=("file", "count"),
            passed=("ok_rules", "sum"),
        )
        per_app["false_alarms"] = per_app["real_screenshots"] - per_app["passed"]
        print(per_app.to_string())

    bad = known[~(known["ok_rules"] & known["ok_history"])]
    if len(bad):
        print("\n=== Screenshots to look at ===")
        cols = ["file", "label", "size", "score_rules", "score_history", "all_amounts", "flags"]
        print(bad[cols].to_string(index=False))
    else:
        print("\nAll screenshots classified correctly.")

    # text the OCR read from genuine / non-payment screenshots that were judged wrongly
    wrong = known[known["label"].isin(["real", "other"]) & ~known["ok_rules"]]
    for _, r in wrong.iterrows():
        print(f"\n--- OCR text of {r['file']} ({r['size']}) ---")
        for t in ocr_text[r["file"]]:
            print(t)

    print("\nFull table saved to:", OUT)


if __name__ == "__main__":
    main()