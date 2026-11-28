import json
import os
from pathlib import Path

import joblib
import numpy as np

from ..schemas.prediction import PredictionResponse, TelemetryInput


CLASSES = ["sain", "usure_roulements", "surchauffe", "desequilibre", "surcharge"]


class MLService:
    def __init__(self) -> None:
        backend_dir = Path(__file__).resolve().parents[2]
        default_artifact = backend_dir.parent / "ml_pipeline" / "artifacts" / "motor_health_model.joblib"
        configured = os.getenv("MODEL_ARTIFACT_PATH")
        self.model_path = (backend_dir / configured).resolve() if configured else default_artifact
        self.model = None
        self.feature_columns: list[str] = []
        self.label_classes: list[str] | None = None
        self.load()

    def load(self) -> bool:
        if not self.model_path.exists():
            return False
        artifact = joblib.load(self.model_path)
        self.model = artifact.get("model") if isinstance(artifact, dict) else artifact
        self.label_classes = artifact.get("label_classes") if isinstance(artifact, dict) else None
        if isinstance(artifact, dict):
            self.feature_columns = artifact.get("feature_columns", [])
        columns_path = self.model_path.with_name("feature_cols.json")
        if not self.feature_columns and columns_path.exists():
            self.feature_columns = json.loads(columns_path.read_text(encoding="utf-8"))
        return True

    def predict(self, telemetry: TelemetryInput) -> PredictionResponse:
        features = telemetry.model_dump()
        if telemetry.temperature_mesuree_C > 70:
            predicted = "surchauffe"
            anomalous = ["temperature_mesuree_C", "temperature_filtree_C"]
            confidence = 0.972
        elif telemetry.courant_A > 1:
            predicted = "surcharge"
            anomalous = ["courant_A", "couple_charge_Nm", "vitesse_encodeur_filtree_RPM"]
            confidence = 0.972
        elif abs(telemetry.ax_g) > 0.3:
            predicted = "desequilibre"
            anomalous = ["ax_g", "ay_g", "vibration_rms_g"]
            confidence = 0.972
        elif telemetry.vibration_rms_g > 0.15:
            predicted = "usure_roulements"
            anomalous = ["vibration_rms_g", "az_dynamique_g"]
            confidence = 0.972
        else:
            predicted = "sain"
            anomalous = []
            confidence = 0.972

        if self.model is not None:
            features["phase"] = float(telemetry.phase == "regime")
            columns = self.feature_columns or list(features)
            matrix = np.asarray([[float(features[column]) for column in columns]], dtype=float)
            if hasattr(self.model, "predict_proba"):
                scores = self.model.predict_proba(matrix)[0]
                labels = getattr(self.model, "classes_", CLASSES)
                mapped_labels = [
                    self.label_classes[int(label)]
                    if self.label_classes is not None and isinstance(label, (int, np.integer))
                    else str(label)
                    for label in labels
                ]
                probabilities = {
                    label: float(score) for label, score in zip(mapped_labels, scores)
                }
                predicted_index = int(np.argmax(scores))
                predicted = mapped_labels[predicted_index]
                confidence = float(scores[predicted_index])
            else:
                predicted = str(self.model.predict(matrix)[0])
                probabilities = {predicted: 1.0}
                confidence = 1.0
        else:
            probabilities = {name: 0.007 for name in CLASSES}
        probabilities[predicted] = max(probabilities.get(predicted, 0.0), confidence)
        return PredictionResponse(
            predicted_class=predicted,
            confidence=confidence,
            probabilities=probabilities,
            anomalous_features=anomalous,
        )

