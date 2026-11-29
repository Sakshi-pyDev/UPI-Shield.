# UPI Fraud Detection using Machine Learning

A machine learning system that estimates whether a UPI transaction is fraudulent,
with an explanation of why it was flagged, a REST API and a Streamlit demo.

> Built on synthetic UPI-style data (no real customer data is used).

## Features
- Synthetic UPI transaction generator with realistic fraud patterns
- EDA, feature engineering and class-imbalance handling (class weights, SMOTE, threshold tuning)
- Comparison of 4 models: Logistic Regression, Random Forest, XGBoost, XGBoost + SMOTE
- SHAP explanations: reasons why a transaction was flagged
- FastAPI backend and Streamlit demo UI

## Results (test set)
| Metric | Value |
|---|---|
| Fraud precision | 86.4% |
| Fraud recall | 86.2% |
| F1 (fraud) | 0.863 |
| PR-AUC | 0.774 |
| ROC-AUC | 0.948 |

The best model is picked automatically by PR-AUC on the validation set, and the
decision threshold is tuned for recall of at least 85%.

## Project structure
```
data/        raw and processed data + generator script
notebooks/   EDA, preprocessing, model training, SHAP
src/         features, prediction logic
api/         FastAPI app
app/         Streamlit demo
models/      saved model and config
tests/       unit tests
reports/     figures, report, presentation
```

## Setup
```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

## How to run
1. Generate data: `python data/generate_data.py`
2. Run notebooks in order: `02_preprocessing_features`, `03_model_training`, `04_evaluation_shap`
3. Start the API: `uvicorn api.main:app --reload` (docs at http://127.0.0.1:8000/docs)
4. Start the demo: `streamlit run app/streamlit_app.py`
5. Run tests: `python -m pytest tests -v`

## Limitations
- Data is synthetic, so real-world performance will differ.
- Features are simplified compared with what real UPI systems use.

## Future work
Graph-based mule account detection, real-time streaming, sequence models (LSTM),
fake QR / phishing link detection.