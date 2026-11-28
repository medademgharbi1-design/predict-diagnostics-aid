from fastapi import APIRouter

from ..schemas.prediction import PredictionResponse, TelemetryInput
from ..services.ml_service import MLService


router = APIRouter()
ml_service = MLService()


@router.post("/api/predict", response_model=PredictionResponse)
def predict(telemetry: TelemetryInput) -> PredictionResponse:
    return ml_service.predict(telemetry)

