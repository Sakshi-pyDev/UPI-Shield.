from pathlib import Path

root = Path(".")

folders = [
    "data/raw", "data/processed",
    "notebooks", "src", "models",
    "api", "app", "tests",
    "reports/figures",
]

files = [
    "data/generate_data.py",
    "notebooks/01_eda.ipynb",
    "notebooks/02_preprocessing_features.ipynb",
    "notebooks/03_model_training.ipynb",
    "notebooks/04_evaluation_shap.ipynb",
    "src/__init__.py", "src/config.py", "src/data_loader.py",
    "src/preprocessing.py", "src/features.py", "src/train.py",
    "src/evaluate.py", "src/explain.py", "src/predict.py",
    "models/model_config.json",
    "api/main.py", "api/schemas.py",
    "app/streamlit_app.py",
    "tests/test_preprocessing.py", "tests/test_predict.py",
    "requirements.txt", "README.md", ".gitignore",
]

for f in folders:
    (root / f).mkdir(parents=True, exist_ok=True)

for f in files:
    p = root / f
    p.parent.mkdir(parents=True, exist_ok=True)
    p.touch(exist_ok=True)

print("Project structure created in:", root.resolve())