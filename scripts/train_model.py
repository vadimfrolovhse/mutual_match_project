from pathlib import Path

import joblib
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "speed_dating_clean.csv"
ARTIFACT_DIR = PROJECT_ROOT / "artifacts"
MODEL_PATH = ARTIFACT_DIR / "match_logreg.joblib"

TARGET = "match"
EXCLUDED = ["match", "decision", "decision_o", "wave"]


def main() -> None:
    df = pd.read_csv(DATA_PATH)

    feature_columns = [
        column
        for column in df.select_dtypes(include="number").columns
        if column not in EXCLUDED
    ]

    train = df[df["wave"] <= 16]
    X_train = train[feature_columns]
    y_train = train[TARGET]

    model = make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        LogisticRegression(max_iter=2000),
    )
    model.fit(X_train, y_train)

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": model,
            "feature_columns": feature_columns,
            "model_version": "logreg-scaled-v1",
        },
        MODEL_PATH,
    )

    print(f"Модель сохранена: {MODEL_PATH}")
    print(f"Признаков: {len(feature_columns)}")
    print(f"Обучающих строк: {len(train)}")


if __name__ == "__main__":
    main()
