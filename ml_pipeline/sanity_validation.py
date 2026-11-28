from pathlib import Path

import pandas as pd


KEY_COLUMNS = ["id_essai", "temps_s", "phase"]


def validate_alignment(measures: pd.DataFrame, truth: pd.DataFrame) -> list[str]:
    issues: list[str] = []
    missing_keys = [column for column in KEY_COLUMNS if column not in measures or column not in truth]
    if missing_keys:
        return [f"Missing alignment column(s): {', '.join(missing_keys)}"]

    measure_keys = measures.set_index(KEY_COLUMNS).index
    truth_keys = truth.set_index(KEY_COLUMNS).index
    missing_truth = len(truth_keys.difference(measure_keys))
    missing_measures = len(measure_keys.difference(truth_keys))
    if missing_truth:
        issues.append(f"{missing_truth} ground-truth rows have no sensor record")
    if missing_measures:
        issues.append(f"{missing_measures} sensor rows have no ground-truth record")
    if measures.isna().any().any():
        issues.append("sensor data contains missing values")
    if truth.isna().any().any():
        issues.append("ground truth contains missing values")
    return issues


def validate_physical_bounds(frame: pd.DataFrame) -> list[str]:
    issues: list[str] = []
    checks = {
        "couple_charge_Nm": (0, None),
        "tension_V": (0, None),
        "courant_A": (0, None),
        "puissance_W": (0, None),
        "vitesse_encodeur_brute_RPM": (0, None),
        "vitesse_encodeur_filtree_RPM": (0, None),
        "counts": (0, None),
        "vibration_rms_g": (0, None),
    }
    for column, (minimum, maximum) in checks.items():
        if column not in frame:
            issues.append(f"Missing sensor column: {column}")
            continue
        if minimum is not None and (frame[column] < minimum).any():
            issues.append(f"{column} contains values below {minimum}")
        if maximum is not None and (frame[column] > maximum).any():
            issues.append(f"{column} contains values above {maximum}")
    return issues


def load_and_validate(measures_path: Path, truth_path: Path) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    measures = pd.read_csv(measures_path)
    truth = pd.read_csv(truth_path)
    issues = validate_alignment(measures, truth)
    issues.extend(validate_physical_bounds(measures))
    return measures, truth, issues
