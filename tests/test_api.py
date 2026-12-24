import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import API_PASSWORD, API_USERNAME
from app.db.session import Base, get_db
from app.main import app
from app.services.model_service import load_model_bundle


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def auth_headers(client):
    response = client.post(
        "/auth/token",
        json={"username": API_USERNAME, "password": API_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def valid_payload():
    bundle = load_model_bundle()
    return {"features": {name: 0.0 for name in bundle["feature_columns"]}}


def test_info(client):
    response = client.get("/info")

    assert response.status_code == 200
    assert response.json()["service"] == "Mutual Match ML API"
    assert response.json()["input_features"] == 60


def test_forward_saves_prediction(client, auth_headers, valid_payload):
    response = client.post(
        "/forward", json=valid_payload, headers=auth_headers
    )

    assert response.status_code == 201
    body = response.json()
    assert body["prediction"] in (0, 1)
    assert 0 <= body["probability_match"] <= 1

    history = client.get("/history", headers=auth_headers)
    assert history.status_code == 200
    assert len(history.json()) == 1


def test_invalid_forward_returns_422(client, auth_headers):
    response = client.post(
        "/forward",
        json={"features": {"age": 25}},
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_history_without_token_returns_401(client):
    response = client.get("/history")

    assert response.status_code == 401


def test_history_pagination_and_filter(client, auth_headers, valid_payload):
    for _ in range(2):
        response = client.post(
            "/forward", json=valid_payload, headers=auth_headers
        )
        assert response.status_code == 201

    page_one = client.get(
        "/history", params={"limit": 1, "offset": 0}, headers=auth_headers
    )
    page_two = client.get(
        "/history", params={"limit": 1, "offset": 1}, headers=auth_headers
    )

    assert len(page_one.json()) == 1
    assert len(page_two.json()) == 1
    assert page_one.json()[0]["id"] != page_two.json()[0]["id"]

    empty = client.get(
        "/history",
        params={"model_version": "not-a-version"},
        headers=auth_headers,
    )
    assert empty.status_code == 200
    assert empty.json() == []

    assert client.get(
        "/history", params={"limit": 0}, headers=auth_headers
    ).status_code == 422
    assert client.get(
        "/history", params={"offset": -1}, headers=auth_headers
    ).status_code == 422


def test_delete_history_is_protected(client, auth_headers, valid_payload):
    created = client.post(
        "/forward", json=valid_payload, headers=auth_headers
    )
    assert created.status_code == 201

    assert client.delete("/history").status_code == 401

    deleted = client.delete("/history", headers=auth_headers)
    assert deleted.status_code == 200
    assert deleted.json()["deleted_count"] == 1

    history = client.get("/history", headers=auth_headers)
    assert history.json() == []
