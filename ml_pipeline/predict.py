from pathlib import Path
from typing import Mapping

import joblib
import pandas as pd

from features import engineer_features


ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"


def load_predictor():
    artifact = joblib.load(ARTIFACT_DIR / "best_motor_model.joblib")
    return artifact["model"], artifact["feature_columns"], artifact["model_name"]


def predict_one(telemetry: Mapping[str, object]) -> tuple[str, dict[str, float], str]:
    model, columns, model_name = load_predictor()
    frame = engineer_features(pd.DataFrame([telemetry]))
    values = frame.reindex(columns=columns, fill_value=0)
    if hasattr(model, "predict_proba"):
        scores = model.predict_proba(values)[0]
        labels = model.classes_
        return str(labels[scores.argmax()]), {
            str(label): float(score) for label, score in zip(labels, scores)
        }, model_name
    prediction = str(model.predict(values)[0])
    return prediction, {}, model_name
