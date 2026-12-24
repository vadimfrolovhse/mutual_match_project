from fastapi import FastAPI

from app.api.auth import router as auth_router
from app.api.predictions import router as predictions_router


app = FastAPI(
    title="Mutual Match ML API",
    description="API для предсказания взаимного мэтча.",
    version="1.0.0",
)

app.include_router(auth_router)
app.include_router(predictions_router)
