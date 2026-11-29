"""
Synthetic UPI transaction generator.
Creates a realistic imbalanced fraud dataset with overlapping patterns
(some fraud looks normal, some legit looks suspicious) so ML is not trivial.
"""
import numpy as np
import pandas as pd
from pathlib import Path

SEED = 42
N_ROWS = 200_000
FRAUD_RATE = 0.015          # 1.5% fraud
CAMOUFLAGE_RATE = 0.10      # fraud rows that look like normal transactions
HARD_NEGATIVE_RATE = 0.002   # legit rows that look suspicious

TXN_TYPES = ["PAY", "COLLECT", "QR", "MOBILE"]

LEGIT = dict(
    amount_mu=6.0, amount_sigma=1.0, type_p=[0.35, 0.05, 0.40, 0.20],
    night_p=0.05, new_receiver_p=0.15, age_scale=700,
    vel1=0.3, vel24=3.0, ratio_mu=0.0, device_p=0.02,
    dist_scale=5.0, drain_a=1.5, drain_b=12.0,
)

FRAUD = dict(
    amount_mu=7.2, amount_sigma=1.3, type_p=[0.25, 0.40, 0.25, 0.10],
    night_p=0.45, new_receiver_p=0.85, age_scale=150,
    vel1=1.8, vel24=9.0, ratio_mu=1.0, device_p=0.45,
    dist_scale=60.0, drain_a=4.0, drain_b=3.0,
)


def gen_features(rng, n, p):
    amount = np.clip(rng.lognormal(p["amount_mu"], p["amount_sigma"], n), 1, 100_000)

    is_night = rng.random(n) < p["night_p"]
    hour = np.where(is_night, rng.integers(0, 6, n), rng.integers(6, 24, n))

    return pd.DataFrame({
        "amount": amount.round(2),
        "hour": hour,
        "day_of_week": rng.integers(0, 7, n),
        "txn_type": rng.choice(TXN_TYPES, n, p=p["type_p"]),
        "sender_account_age_days": np.clip(rng.exponential(p["age_scale"], n), 1, 3650).astype(int),
        "receiver_is_new": (rng.random(n) < p["new_receiver_p"]).astype(int),
        "txns_last_1h": rng.poisson(p["vel1"], n),
        "txns_last_24h": rng.poisson(p["vel24"], n),
        "avg_amount_ratio": rng.lognormal(p["ratio_mu"], 0.5, n).round(3),
        "device_changed": (rng.random(n) < p["device_p"]).astype(int),
        "location_distance_km": rng.exponential(p["dist_scale"], n).round(2),
        "balance_drained_pct": (rng.beta(p["drain_a"], p["drain_b"], n) * 100).round(2),
    })


def generate(n=N_ROWS, fraud_rate=FRAUD_RATE, seed=SEED):
    rng = np.random.default_rng(seed)

    is_fraud = rng.random(n) < fraud_rate
    legit_like = gen_features(rng, n, LEGIT)
    fraud_like = gen_features(rng, n, FRAUD)

    use_fraud_profile = (
        (is_fraud & (rng.random(n) > CAMOUFLAGE_RATE))
        | (~is_fraud & (rng.random(n) < HARD_NEGATIVE_RATE))
    )

    df = pd.DataFrame({
        col: np.where(use_fraud_profile, fraud_like[col], legit_like[col])
        for col in legit_like.columns
    })

    df.insert(0, "txn_id", [f"TXN{i:08d}" for i in range(n)])
    df.insert(1, "sender_id", [f"user{u}@upi" for u in rng.integers(1000, 50000, n)])
    df.insert(2, "receiver_id", [f"user{u}@upi" for u in rng.integers(1000, 50000, n)])
    df["is_fraud"] = is_fraud.astype(int)
    return df


if __name__ == "__main__":
    df = generate()
    out_dir = Path(__file__).resolve().parent / "raw"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "upi_transactions.csv"
    df.to_csv(out_path, index=False)

    print("Saved:", out_path)
    print("Shape:", df.shape)
    print("Fraud count:", df["is_fraud"].sum(), f"({df['is_fraud'].mean():.2%})")
    print(df.head())