import streamlit as st

from src import db
from src.predict import predict_transaction

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
TYPES = ["PAY", "COLLECT", "QR", "MOBILE"]

SAFE = dict(amount=450.0, hour=14, day=2, txn_type="PAY", age=800,
            new_receiver=False, tx1h=0, tx24h=2, ratio=1.0,
            device=False, dist=3.0, drain=5)
FRAUD = dict(amount=25000.0, hour=2, day=5, txn_type="COLLECT", age=40,
             new_receiver=True, tx1h=3, tx24h=12, ratio=4.5,
             device=True, dist=120.0, drain=85)


def load_preset(preset):
    for k, v in preset.items():
        st.session_state[k] = v


if "amount" not in st.session_state:
    load_preset(SAFE)

st.title("📊 Transaction Risk Check")
st.caption("A machine learning model scores a transaction using behaviour signals "
           "(time, new payee, device change, velocity...) and explains why.")

b1, b2, _ = st.columns([1, 1, 2])
b1.button("✅ Load safe example", on_click=load_preset, args=(SAFE,), width="stretch")
b2.button("🚨 Load fraud-like example", on_click=load_preset, args=(FRAUD,), width="stretch")

left, right = st.columns(2, gap="large")

with left:
    st.subheader("Transaction details")
    c1, c2 = st.columns(2)
    amount = c1.number_input("Amount (₹)", min_value=1.0, max_value=1_000_000.0, step=100.0, key="amount")
    txn_type = c2.selectbox("Transaction type", TYPES, key="txn_type")

    c3, c4 = st.columns(2)
    hour = c3.slider("Hour of day (0-23)", 0, 23, key="hour")
    day = c4.selectbox("Day of week", list(range(7)), format_func=lambda i: DAYS[i], key="day")

    c5, c6 = st.columns(2)
    age = c5.number_input("Sender account age (days)", min_value=0, max_value=3650, step=1, key="age")
    ratio = c6.number_input("Amount vs usual amount (x)", min_value=0.0, max_value=50.0, step=0.1, key="ratio")

    c7, c8 = st.columns(2)
    tx1h = c7.number_input("Transactions in last 1 hour", min_value=0, max_value=50, step=1, key="tx1h")
    tx24h = c8.number_input("Transactions in last 24 hours", min_value=0, max_value=200, step=1, key="tx24h")

    dist = st.number_input("Distance from usual location (km)", min_value=0.0, max_value=5000.0, step=1.0, key="dist")
    drain = st.slider("Share of balance being sent (%)", 0, 100, key="drain")

    c9, c10 = st.columns(2)
    new_receiver = c9.checkbox("Receiver is new (first time)", key="new_receiver")
    device = c10.checkbox("New / changed device", key="device")

    run = st.button("Analyze transaction", type="primary", width="stretch")

with right:
    st.subheader("Result")
    if not run:
        st.info("Fill in the details (or load an example) and click **Analyze transaction**.")
    else:
        txn = dict(
            amount=amount, hour=hour, day_of_week=day, txn_type=txn_type,
            sender_account_age_days=age, receiver_is_new=int(new_receiver),
            txns_last_1h=tx1h, txns_last_24h=tx24h, avg_amount_ratio=ratio,
            device_changed=int(device), location_distance_km=dist,
            balance_drained_pct=drain,
        )
        with st.spinner("Analyzing..."):
            res = predict_transaction(txn)
        db.log_transaction(txn, res)

        prob, risk = res["fraud_probability"], res["risk_level"]
        if risk == "HIGH":
            st.error("🚨 HIGH RISK: likely fraud, block or verify this transaction")
        elif risk == "MEDIUM":
            st.warning("⚠️ MEDIUM RISK: suspicious, ask for extra verification")
        else:
            st.success("✅ LOW RISK: looks like a normal transaction")

        m1, m2 = st.columns(2)
        m1.metric("Fraud probability", f"{prob:.1%}")
        m2.metric("Alert threshold", f"{res['threshold']:.1%}")
        st.progress(min(prob, 1.0))

        if res["reasons"]:
            st.markdown("**Why was this flagged?**")
            for reason in res["reasons"]:
                st.markdown(f"- {reason}")