from __future__ import annotations

import json
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.preprocessing import LabelEncoder


TARGET_COLUMN = "id_essai"

INPUT_COLUMNS = [
    "temps_s",
    "phase",
    "couple_charge_Nm",
    "tension_V",
    "courant_A",
    "puissance_W",
    "vitesse_encodeur_brute_RPM",
    "vitesse_encodeur_filtree_RPM",
    "counts",
    "position_deg",
    "temperature_mesuree_C",
    "temperature_filtree_C",
    "ax_g",
    "ay_g",
    "az_g",
    "az_dynamique_g",
    "vibration_rms_g",
]

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
DEFAULT_CSV = PROJECT_ROOT / "data" / "raw" / "mesures_capteurs.csv"
DEFAULT_ARTIFACTS = SCRIPT_DIR / "artifacts"


def resolve_csv_path(csv_path: str | Path | None = None) -> Path:
    candidates: list[Path] = []
    if csv_path is not None:
        candidates.append(Path(csv_path))
    candidates.extend([
        DEFAULT_CSV,
        PROJECT_ROOT / "mesures_capteurs.csv",
        SCRIPT_DIR / "mesures_capteurs.csv",
        Path("mesures_capteurs.csv"),
    ])

    seen: set[str] = set()
    for candidate in candidates:
        key = str(candidate)
        if key in seen:
            continue
        seen.add(key)
        if candidate.exists():
            return candidate.resolve()

    raise FileNotFoundError(
        "Impossible de trouver mesures_capteurs.csv. Chemins vérifiés :\n- "
        + "\n- ".join(str(p.resolve()) if p.is_absolute() else str((Path.cwd() / p).resolve()) for p in candidates)
    )


def prepare_inputs(df: pd.DataFrame) -> pd.DataFrame:
    """Prépare X uniquement à partir des colonnes de mesures_capteurs.csv."""
    X = df[INPUT_COLUMNS].copy()
    X["phase"] = (X["phase"].astype(str).str.strip().str.lower() == "regime").astype(np.int64)

    for col in INPUT_COLUMNS:
        if col != "phase":
            X[col] = pd.to_numeric(X[col], errors="coerce")

    X = X.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return X


def split_80_20_contiguous(
    X: pd.DataFrame,
    y: pd.Series,
    groups: pd.Series,
    train_ratio: float = 0.80,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Découpe chaque classe en 80 % train et 20 % test en blocs temporels contigus."""
    train_idx: list[int] = []
    test_idx: list[int] = []

    helper = pd.DataFrame({"grp": groups.values, "idx": X.index.values})
    for _, sub in helper.groupby("grp", sort=False):
        idxs = sub["idx"].tolist()
        cut = int(len(idxs) * train_ratio)
        train_idx.extend(idxs[:cut])
        test_idx.extend(idxs[cut:])

    return X.loc[train_idx], X.loc[test_idx], y.loc[train_idx], y.loc[test_idx]


def main(
    csv_path: str | Path | None = None,
    output_dir: str | Path | None = None,
) -> None:
    resolved_csv = resolve_csv_path(csv_path)
    out_path = Path(output_dir).resolve() if output_dir is not None else DEFAULT_ARTIFACTS.resolve()

    df = pd.read_csv(resolved_csv)

    missing_cols = [c for c in INPUT_COLUMNS + [TARGET_COLUMN] if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Colonnes manquantes dans {resolved_csv} : {missing_cols}")

    X = prepare_inputs(df)
    y_raw = df[TARGET_COLUMN].astype(str)

    encoder = LabelEncoder()
    y = pd.Series(encoder.fit_transform(y_raw), index=X.index)

    X_train, X_test, y_train, y_test = split_80_20_contiguous(X, y, y_raw, train_ratio=0.80)

    models = {
        "xgboost": xgb.XGBClassifier(
            n_estimators=300,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            objective="multi:softprob",
            eval_metric="mlogloss",
            random_state=42,
            n_jobs=-1,
        ),
        "lightgbm": lgb.LGBMClassifier(
            n_estimators=300,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            objective="multiclass",
            random_state=42,
            n_jobs=-1,
            verbosity=-1,
        ),
    }

    results: dict[str, dict[str, float]] = {}
    fitted: dict[str, object] = {}

    for name, clf in models.items():
        clf.fit(X_train, y_train)
        y_pred = clf.predict(X_test)
        results[name] = {
            "accuracy": float(accuracy_score(y_test, y_pred)),
            "balanced_accuracy": float(balanced_accuracy_score(y_test, y_pred)),
            "macro_f1": float(f1_score(y_test, y_pred, average="macro")),
        }
        fitted[name] = clf

    best_name = max(results, key=lambda m: results[m]["macro_f1"])
    best_model = fitted[best_name]
    best_preds = best_model.predict(X_test)

    out_path.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        {
            "model": best_model,
            "model_name": best_name,
            "feature_columns": list(X.columns),
            "label_classes": encoder.classes_.tolist(),
        },
        out_path / "motor_health_model.joblib",
    )
    (out_path / "metrics_80_20.json").write_text(
        json.dumps(
            {
                "source_csv": str(resolved_csv),
                "split": "80_train_20_test",
                "train_rows": int(len(X_train)),
                "test_rows": int(len(X_test)),
                "best_model": best_name,
                "test_metrics": results,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Dataset utilisé : {resolved_csv}")
    print("Test Metrics (80/20):")
    print(json.dumps(results, indent=2))
    print(f"\nBest model: {best_name}")
    print("\nClassification Report:")
    print(classification_report(y_test, best_preds, target_names=encoder.classes_.tolist(), digits=4))
    print("Confusion Matrix:")
    print(confusion_matrix(y_test, best_preds))


if __name__ == "__main__":
    main()