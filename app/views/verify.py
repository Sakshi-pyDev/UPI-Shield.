import hashlib
from datetime import datetime

import pandas as pd
import streamlit as st

from src import db
from src.screenshot.verifier import verify_screenshot

ICON = {"pass": "✅", "warn": "⚠️", "fail": "❌", "info": "ℹ️"}
ORDER = {"fail": 0, "warn": 1, "pass": 2, "info": 3}

st.title("🔍 Verify Payment Screenshot")
st.caption("Upload a screenshot or take a photo of the payment screen. The image itself is not stored. "
           "Only the amount, reference number, names and an image fingerprint are saved to your account.")

mode = st.radio("How do you want to add the payment?",
                ["📁 Upload a file", "📷 Take a photo"],
                horizontal=True, label_visibility="collapsed")

if mode.startswith("📁"):
    source = "upload"
    file = st.file_uploader("Upload screenshot", type=["png", "jpg", "jpeg", "webp"],
                            label_visibility="collapsed")
    if not file:
        st.info("Upload a payment screenshot to begin.")
        st.stop()
else:
    source = "camera"
    st.caption("Hold the phone steady, fill the frame with the payment screen and avoid glare. "
               "A photo of a screen is checked less reliably than a real screenshot.")
    file = st.camera_input("Take a photo of the payment screen", label_visibility="collapsed")
    if not file:
        st.stop()

data = file.getvalue()
key = f"{source}-{hashlib.md5(data).hexdigest()[:12]}"
label = file.name if source == "upload" else "Camera photo"

left, right = st.columns([1, 1.4], gap="large")

with left:
    st.image(data, caption=label, width="stretch")
    customer = st.text_input("Customer name (optional)", key=f"cust-{key}",
                             placeholder="Who is paying you?",
                             help="Some apps (like PhonePe) do not show the payer's name. "
                                  "Type it here so you can find this payment later.")
    go = st.button("Verify payment", type="primary", width="stretch")

with right:
    if go:
        with st.spinner("Reading and checking the payment..."):
            uid = st.session_state["user"]["id"]
            res = verify_screenshot(data, use_history=True, user_id=uid, source=source)
            log_name = label if source == "upload" else f"camera_{datetime.now():%Y%m%d_%H%M%S}.jpg"
            rec_id = db.log_screenshot(res, log_name, uid, customer_name=customer)
        st.session_state["verify"] = {"key": key, "res": res, "rec_id": rec_id,
                                      "customer": customer.strip()}

    state = st.session_state.get("verify")
    if not state or state["key"] != key:
        st.info("Click **Verify payment** to run the checks.")
        st.stop()

    res, f = state["res"], state["res"]["fields"]
    verdict = res["verdict"]
    flags = [c for c in res["checks"] if c["status"] in ("fail", "warn")]

    if verdict == "NO MAJOR RED FLAGS":
        st.success("✅ LOOKS GENUINE")
    elif verdict == "SUSPICIOUS":
        st.warning("⚠️ SUSPICIOUS: check this payment manually")
    elif verdict == "NOT A PAYMENT SCREENSHOT":
        st.info("ℹ️ NOT A PAYMENT SCREENSHOT")
    else:
        st.error("🚨 LIKELY FAKE: do not accept")

    m1, m2 = st.columns(2)
    m1.metric("Trust score", f"{res['score']}/100")
    m2.metric("Red flags", len(flags))
    st.progress(res["score"] / 100)

    st.markdown("**Red flags**")
    if flags:
        for c in sorted(flags, key=lambda c: ORDER[c["status"]]):
            st.markdown(f"{ICON[c['status']]} **{c['name']}**: {c['detail']}")
    else:
        st.markdown("None found.")

    details = {
        "Amount": f"₹{f['amount']:,.2f}" if f["amount"] is not None else "-",
        "Status": f["status"].title(),
        "App": f["app"] or "-",
        "Paid by": state["customer"] or f.get("payer_name") or "-",
        "Paid to": f.get("receiver_name") or "-",
        "Date & time": f"{f['datetime']:%d %b %Y, %I:%M %p}" if f["datetime"] else "-",
        "UTR / Txn ID": f["utr"] or f["alt_txn_id"] or "-",
        "UPI ID": ", ".join(u["id"] for u in f["upi_ids"]) or "-",
    }
    with st.expander("Details read from the screenshot"):
        st.table(pd.DataFrame({"Value": details}))
        st.caption("Names are read by OCR and may be joined together or slightly wrong. "
                   "Check them against the screenshot.")

    st.caption("This tool finds warning signs. It cannot prove that money reached your account.")