import numpy as np
import pandas as pd


NUMERIC_FEATURES = [
    "temps_s",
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


def engineer_features(frame: pd.DataFrame, window: int = 10) -> pd.DataFrame:
    result = frame.copy()
    if "phase" in result:
        result["phase_regime"] = (result["phase"].astype(str).str.lower() == "regime").astype(float)
        result["phase_demarrage"] = (result["phase"].astype(str).str.lower() == "demarrage").astype(float)
    numeric = [column for column in NUMERIC_FEATURES if column in result]

    result["speed_delta_RPM"] = result["vitesse_encodeur_brute_RPM"] - result["vitesse_encodeur_filtree_RPM"]
    result["temperature_delta_C"] = result["temperature_mesuree_C"] - result["temperature_filtree_C"]
    result["current_temperature_interaction"] = result["courant_A"] * result["temperature_mesuree_C"]
    result["vibration_vector_rms_g"] = np.sqrt(
        result["ax_g"] ** 2 + result["ay_g"] ** 2 + result["az_g"] ** 2
    )

    sort_columns = [column for column in ("id_essai", "temps_s") if column in result]
    if sort_columns:
        result = result.sort_values(sort_columns)
        grouped = result.groupby("id_essai", sort=False) if "id_essai" in result else None
        for column in numeric:
            if grouped is not None:
                result[f"{column}_window_mean"] = grouped[column].transform(
                    lambda values: values.rolling(window, min_periods=1).mean()
                )
                result[f"{column}_window_std"] = grouped[column].transform(
                    lambda values: values.rolling(window, min_periods=1).std()
                )
            else:
                result[f"{column}_window_mean"] = result[column].rolling(window, min_periods=1).mean()
                result[f"{column}_window_std"] = result[column].rolling(window, min_periods=1).std()

    return result.fillna(0)
