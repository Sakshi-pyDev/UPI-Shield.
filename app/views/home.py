import streamlit as st

import home_ui as ui
from src import db

user = st.session_state["user"]
shots = db.screenshot_history(user["id"])

total = len(shots)
genuine = int((shots["verdict"] == "NO MAJOR RED FLAGS").sum()) if total else 0
flagged = int(shots["verdict"].isin(["SUSPICIOUS", "HIGH RISK OF FAKE / TAMPERED"]).sum()) if total else 0

st.markdown(ui.css(), unsafe_allow_html=True)

# ---------------------------------------------------------------- hero
left, right = st.columns([1.05, 1], gap="large", vertical_alignment="center")

with left:
    st.markdown(ui.hero_text(), unsafe_allow_html=True)
    b1, b2, _ = st.columns([1, 0.8, 0.5])
    with b1:
        with st.container(key="cta_primary"):
            st.page_link("views/verify.py", label="Verify a payment", icon=":material/verified_user:")
    with b2:
        with st.container(key="cta_secondary"):
            st.page_link("views/dashboard.py", label="My checks", icon=":material/history:")

with right:
    st.markdown(ui.hero_art(), unsafe_allow_html=True)

# ---------------------------------------------------------------- the rest
st.markdown(ui.stats(total, genuine, flagged), unsafe_allow_html=True)
st.markdown(ui.how_it_works(), unsafe_allow_html=True)
st.markdown(ui.checks(), unsafe_allow_html=True)
st.markdown(ui.notice(), unsafe_allow_html=True)
st.markdown(ui.footer(), unsafe_allow_html=True)