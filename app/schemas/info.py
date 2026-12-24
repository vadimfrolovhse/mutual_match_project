from pydantic import BaseModel


class InfoResponse(BaseModel):
    service: str
    description: str
    model_version: str
    input_features: int
