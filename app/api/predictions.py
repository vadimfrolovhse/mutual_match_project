from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id
from app.db.session import get_db
from app.models.prediction import PredictionRecord
from app.schemas.history import DeleteHistoryResponse, PredictionResponse
from app.schemas.info import InfoResponse
from app.schemas.prediction import PredictionRequest
from app.services.model_service import (
    FeatureSetError,
    load_model_bundle,
    predict_match,
)


router = APIRouter(tags=["predictions"])


@router.get("/info", response_model=InfoResponse)
def get_info() -> InfoResponse:
    bundle = load_model_bundle()
    return InfoResponse(
        service="Mutual Match ML API",
        description="Предсказывает вероятность взаимного мэтча.",
        model_version=bundle["model_version"],
        input_features=len(bundle["feature_columns"]),
    )


@router.post(
    "/forward",
    response_model=PredictionResponse,
    status_code=status.HTTP_201_CREATED,
)
def forward(
    payload: PredictionRequest,
    user_id: Annotated[str, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db)],
) -> PredictionRecord:
    try:
        result = predict_match(payload.features)
    except FeatureSetError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    record = PredictionRecord(user_id=user_id, **result)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/history", response_model=list[PredictionResponse])
def get_history(
    user_id: Annotated[str, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    model_version: Annotated[str | None, Query(max_length=100)] = None,
) -> list[PredictionRecord]:
    statement = select(PredictionRecord).where(
        PredictionRecord.user_id == user_id
    )

    if model_version is not None:
        statement = statement.where(
            PredictionRecord.model_version == model_version
        )

    statement = (
        statement
        .order_by(PredictionRecord.id)
        .offset(offset)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


@router.delete("/history", response_model=DeleteHistoryResponse)
def delete_history(
    user_id: Annotated[str, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db)],
) -> DeleteHistoryResponse:
    result = db.execute(
        delete(PredictionRecord).where(
            PredictionRecord.user_id == user_id
        )
    )
    db.commit()
    return DeleteHistoryResponse(deleted_count=result.rowcount or 0)
