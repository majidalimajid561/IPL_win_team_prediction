import joblib
import numpy as np
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH=BASE_DIR / "Models" / "ipl_pred_model.pkl"

model=None
try:
    model=joblib.load(MODEL_PATH)
    model_version='1.0.0'
except Exception as e:
    raise FileNotFoundError(f"The file at /Models/ipl_pred_model.pkl was not found.")


def prediction(input):
    if model==None:
            return "Modle did not loaded"
    data=pd.DataFrame([input])
    probs=model.predict_proba(data)
    return probs