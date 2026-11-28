from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


Phase = Literal["demarrage", "regime"]
FaultClass = Literal["sain", "usure_roulements", "surchauffe", "desequilibre", "surcharge"]


class TelemetryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phase: Phase
    temps_s: float
    couple_charge_Nm: float = Field(ge=0)
    tension_V: float = Field(gt=0)
    courant_A: float = Field(ge=0)
    puissance_W: float = Field(ge=0)
    vitesse_encodeur_brute_RPM: float
    vitesse_encodeur_filtree_RPM: float
    counts: int = Field(ge=0)
    position_deg: float
    temperature_mesuree_C: float
    temperature_filtree_C: float
    ax_g: float
    ay_g: float
    az_g: float
    az_dynamique_g: float
    vibration_rms_g: float = Field(ge=0)


class PredictionResponse(BaseModel):
    predicted_class: FaultClass
    confidence: float = Field(ge=0, le=1)
    probabilities: dict[str, float]
    anomalous_features: list[str]

