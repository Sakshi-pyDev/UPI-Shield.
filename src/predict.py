import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap

from src.features import add_features

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "fraud_model.joblib"
CONFIG_PATH = ROOT / "models" / "model_config.json"

# feature name -> plain English reason
REASON_TEXT = {
    "receiver_is_new": "Payment to a new receiver",
    "device_changed": "Transaction from a new device",
    "is_night": "Late-night transaction",
    "hour": "Late-night transaction",
    "is_collect": "Collect request (money pulled from you)",
    "type_COLLECT": "Collect request (money pulled from you)",
    "balance_drained_pct": "Large share of balance being sent",
    "high_drain": "Large share of balance being sent",
    "location_distance_km": "Far from the usual location",
    "txns_last_1h": "Unusually many transactions in the last hour",
    "txns_last_24h": "Unusually many transactions in the last 24 hours",
    "high_velocity": "Unusually many transactions in the last hour",
    "avg_amount_ratio": "Amount much higher than the user's usual amount",
    "amount": "Unusually high amount",
    "log_amount": "Unusually high amount",
    "sender_account_age_days": "Recently created account",
    "risk_signals": "Multiple risk signals together",
}


@lru_cache(maxsize=1)
def _load():
    model = joblib.load(MODEL_PATH)
    config = json.loads(CONFIG_PATH.read_text())

    if hasattr(model, "named_steps"):
        clf = model.named_steps["clf"]
        scaler = model.named_steps.get("scaler")
    else:
        clf, scaler = model, None

    n_features = len(config["feature_columns"])
    if config["model_name"] == "Logistic Regression":
        explainer = shap.LinearExplainer(clf, np.zeros((1, n_features)))
    else:
        explainer = shap.TreeExplainer(clf)
    return model, scaler, explainer, config


def _shap_row(explainer, X):
    sv = explainer.shap_values(X)
    if isinstance(sv, list):
        sv = sv[1]
    elif np.ndim(sv) == 3:
        sv = sv[:, :, 1]
    return sv[0]


def predict_transaction(txn: dict, top_k: int = 4) -> dict:
    model, scaler, explainer, config = _load()
    cols = config["feature_columns"]
    threshold = config["threshold"]

    X = add_features(pd.DataFrame([txn]))[cols]
    proba = float(model.predict_proba(X)[0, 1])

    if proba >= threshold:
        risk = "HIGH"
    elif proba >= threshold * 0.5:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    reasons = []
    if risk != "LOW":
        X_used = pd.DataFrame(scaler.transform(X), columns=cols) if scaler is not None else X
        s = _shap_row(explainer, X_used)
        for j in np.argsort(-s):
            if s[j] <= 0 or len(reasons) >= top_k:
                break
            text = REASON_TEXT.get(cols[j])
            if text and text not in reasons:
                reasons.append(text)

    return {
        "fraud_probability": round(proba, 4),
        "risk_level": risk,
        "is_fraud": proba >= threshold,
        "threshold": round(float(threshold), 4),
        "reasons": reasons,
    }