from typing import Literal
from pydantic import BaseModel, Field


class Transaction(BaseModel):
    amount: float = Field(..., gt=0, le=1_000_000)
    hour: int = Field(..., ge=0, le=23)
    day_of_week: int = Field(..., ge=0, le=6)
    txn_type: Literal["PAY", "COLLECT", "QR", "MOBILE"]
    sender_account_age_days: int = Field(..., ge=0)
    receiver_is_new: int = Field(..., ge=0, le=1)
    txns_last_1h: int = Field(..., ge=0)
    txns_last_24h: int = Field(..., ge=0)
    avg_amount_ratio: float = Field(..., ge=0)
    device_changed: int = Field(..., ge=0, le=1)
    location_distance_km: float = Field(..., ge=0)
    balance_drained_pct: float = Field(..., ge=0, le=100)

    model_config = {
        "json_schema_extra": {
            "example": {
                "amount": 25000,
                "hour": 2,
                "day_of_week": 5,
                "txn_type": "COLLECT",
                "sender_account_age_days": 40,
                "receiver_is_new": 1,
                "txns_last_1h": 3,
                "txns_last_24h": 12,
                "avg_amount_ratio": 4.5,
                "device_changed": 1,
                "location_distance_km": 120,
                "balance_drained_pct": 85,
            }
        }
    }


class Prediction(BaseModel):
    fraud_probability: float
    risk_level: str
    is_fraud: bool
    threshold: float
    reasons: list[str]