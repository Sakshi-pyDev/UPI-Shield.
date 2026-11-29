import re
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from src import db

user = st.session_state["user"]

RESULT_GROUPS = {
    "All": None,
    "No red flags": ["NO MAJOR RED FLAGS"],
    "Suspicious / high risk": ["SUSPICIOUS", "HIGH RISK OF FAKE / TAMPERED"],
    "Not a payment": ["NOT A PAYMENT SCREENSHOT"],
}


def _norm(s) -> str:
    """Lowercase letters and digits only, so 'prem narayan' matches 'PREMNARAYAN'."""
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


st.title("📈 My Checks")

shots = db.screenshot_history(user["id"])

if shots.empty:
    st.info("No payments checked yet. Go to **Verify Screenshot** to run your first check.")
else:
    shots["app"] = shots["app"].fillna("Unknown")
    shots["customer"] = shots["customer"].fillna("")
    shots["paid_to"] = shots["paid_to"].fillna("")
    shots["created"] = pd.to_datetime(shots["created_at"])

    # ------------------------------------------------ search and filters
    c1, c2 = st.columns([2, 1])
    query = c1.text_input("🔎 Search", placeholder="Name, receiver, UTR or file name")
    period = c2.selectbox("Period", ["All time", "Today", "Last 7 days", "Last 30 days"])

    result = st.radio("Result", list(RESULT_GROUPS), horizontal=True)
    apps_sel = st.multiselect("App", sorted(shots["app"].unique()), placeholder="All apps")

    view = shots.copy()
    now = datetime.now()
    if period == "Today":
        view = view[view["created"].dt.date == now.date()]
    elif period == "Last 7 days":
        view = view[view["created"] >= now - timedelta(days=7)]
    elif period == "Last 30 days":
        view = view[view["created"] >= now - timedelta(days=30)]

    group = RESULT_GROUPS[result]
    if group:
        view = view[view["verdict"].isin(group)]
    if apps_sel:
        view = view[view["app"].isin(apps_sel)]

    q = _norm(query)
    if q and len(view):
        hay = view[["customer", "paid_to", "utr", "filename"]].fillna("").astype(str)
        hay = hay.apply(lambda col: col.map(_norm)).apply("|".join, axis=1)
        view = view[hay.str.contains(q, regex=False)]

    # ------------------------------------------------ summary
    m1, m2 = st.columns(2)
    m1.metric("Showing", f"{len(view)} of {len(shots)}")
    m2.metric("Suspicious or high risk",
              int(view["verdict"].isin(RESULT_GROUPS["Suspicious / high risk"]).sum()))

    if view.empty:
        st.info("No checks match these filters.")
    else:
        table = pd.DataFrame({
            "Checked at": view["created_at"],
            "Customer": view["customer"].replace("", "-"),
            "Paid to": view["paid_to"].replace("", "-"),
            "Amount": view["amount"],
            "Result": view["verdict"],
            "Score": view["score"],
            "App": view["app"],
            "UTR": view["utr"].fillna("-"),
            "File": view["filename"],
        })
        st.dataframe(
            table, width="stretch", hide_index=True,
            column_config={"Amount": st.column_config.NumberColumn(format="₹%.2f")},
        )
        st.download_button("Download this view as CSV", table.to_csv(index=False).encode(),
                           "my_checks.csv", "text/csv")

st.divider()
with st.expander("Privacy and data"):
    st.caption("Only you can see these checks. Deleting removes them permanently.")
    sure = st.checkbox("I understand this deletes all my saved checks")
    if st.button("Delete my history", disabled=not sure):
        db.delete_my_history(user["id"])
        st.rerun()

    st.divider()
    sure2 = st.checkbox("I understand this deletes my account and all my data")
    if st.button("Delete my account", disabled=not sure2):
        db.delete_account(user["id"])
        st.session_state.clear()
        st.rerun()