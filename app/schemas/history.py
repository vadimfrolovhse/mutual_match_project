from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PredictionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    prediction: int = Field(ge=0, le=1)
    probability_match: float = Field(ge=0, le=1)
    model_version: str
    created_at: datetime


class DeleteHistoryResponse(BaseModel):
    deleted_count: int
