from pydantic import BaseModel, ConfigDict, Field, FiniteFloat


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    features: dict[str, FiniteFloat] = Field(
        min_length=60,
        max_length=60,
        description="Ровно 60 числовых признаков, используемых моделью.",
    )


class PredictionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    prediction: int = Field(ge=0, le=1)
    probability_match: float = Field(ge=0, le=1)
    model_version: str
    created_at: str
