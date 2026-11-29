import numpy as np
import pandas as pd

TXN_TYPES = ["PAY", "COLLECT", "QR", "MOBILE"]
DROP_COLS = ["txn_id", "sender_id", "receiver_id", "txn_type", "is_fraud"]


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["is_night"] = (df["hour"] < 6).astype(int)
    df["log_amount"] = np.log1p(df["amount"])
    df["high_velocity"] = (df["txns_last_1h"] >= 2).astype(int)
    df["high_drain"] = (df["balance_drained_pct"] > 50).astype(int)
    df["is_collect"] = (df["txn_type"] == "COLLECT").astype(int)
    df["risk_signals"] = df[
        ["receiver_is_new", "device_changed", "is_night", "is_collect"]
    ].sum(axis=1)

    for t in TXN_TYPES:
        df[f"type_{t}"] = (df["txn_type"] == t).astype(int)
    return df


def get_feature_columns(df: pd.DataFrame) -> list:
    return [c for c in df.columns if c not in DROP_COLS]