from src.predict import predict_transaction

SAFE = dict(amount=450, hour=14, day_of_week=2, txn_type="PAY",
            sender_account_age_days=800, receiver_is_new=0, txns_last_1h=0,
            txns_last_24h=2, avg_amount_ratio=1.0, device_changed=0,
            location_distance_km=3, balance_drained_pct=5)

FRAUD = dict(amount=25000, hour=2, day_of_week=5, txn_type="COLLECT",
             sender_account_age_days=40, receiver_is_new=1, txns_last_1h=3,
             txns_last_24h=12, avg_amount_ratio=4.5, device_changed=1,
             location_distance_km=120, balance_drained_pct=85)


def test_safe_transaction_is_low_risk():
    out = predict_transaction(SAFE)
    assert out["risk_level"] == "LOW"
    assert out["is_fraud"] is False


def test_fraud_transaction_is_flagged():
    out = predict_transaction(FRAUD)
    assert out["is_fraud"] is True
    assert out["risk_level"] == "HIGH"
    assert len(out["reasons"]) > 0


def test_probability_in_range():
    assert 0.0 <= predict_transaction(SAFE)["fraud_probability"] <= 1.0