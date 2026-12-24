from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import pandas as pd


class FeatureSetError(ValueError):
    """Запрос содержит неверный набор признаков."""


@lru_cache(maxsize=1)
def load_model_bundle() -> dict[str, Any]:
    project_root = Path(__file__).resolve().parents[2]
    model_path = project_root / "artifacts" / "match_logreg.joblib"

    if not model_path.is_file():
        raise FileNotFoundError(
            f"Файл модели не найден: {model_path}. "
            "Сначала выполните python scripts/train_model.py."
        )

    return joblib.load(model_path)


def predict_match(features: dict[str, float]) -> dict[str, int | float | str]:
    bundle = load_model_bundle()
    model = bundle["model"]
    feature_columns = bundle["feature_columns"]

    expected = set(feature_columns)
    received = set(features)

    missing = sorted(expected - received)
    extra = sorted(received - expected)

    if missing or extra:
        details = []
        if missing:
            details.append(f"не хватает признаков: {missing}")
        if extra:
            details.append(f"неизвестные признаки: {extra}")
        raise FeatureSetError("; ".join(details))

    row = pd.DataFrame(
        [[features[name] for name in feature_columns]],
        columns=feature_columns,
    )

    prediction = int(model.predict(row)[0])
    class_one_index = list(model.classes_).index(1)
    probability_match = float(model.predict_proba(row)[0, class_one_index])

    return {
        "prediction": prediction,
        "probability_match": probability_match,
        "model_version": bundle["model_version"],
    }
