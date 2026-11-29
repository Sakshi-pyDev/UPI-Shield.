import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI

from api.schemas import Prediction, Transaction
from src.predict import predict_transaction

app = FastAPI(title="UPI Fraud Detection API", version="1.0")


@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/predict", response_model=Prediction)
def predict(txn: Transaction):
    return predict_transaction(txn.model_dump())