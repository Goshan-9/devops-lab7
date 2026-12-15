
import os
import importlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Тестовые переменные окружения
os.environ["DB_ADDR"] = "localhost"
os.environ["DB_USER"] = "test"
os.environ["DB_PASSWORD"] = "test"
os.environ["DB_NAME"] = "test"

from user_backend.__main__ import app
from user_backend.models.base import Base


@pytest.fixture
def client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSession = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    Base.metadata.create_all(bind=engine)

    class TestDatabase:
        def __enter__(self):
            self.session = TestingSession()
            return self.session

        def __exit__(self, exc_type, exc_val, exc_tb):
            if exc_type is not None:
                self.session.rollback()
            else:
                self.session.commit()

            self.session.close()
            return False

    user_module = importlib.import_module("user_backend.routers.user")
    monkeypatch.setattr(user_module, "Database", TestDatabase)

    with TestClient(app) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_create_and_get_user(client):
    response = client.post(
        "/api/v1/users/",
        json={"name": "Ivan", "age": 20, "male": True},
    )

    assert response.status_code == 201

    user_id = response.json()

    response = client.get(f"/api/v1/users/{user_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Ivan"


def test_get_users(client):
    response = client.get("/api/v1/users/")

    assert response.status_code == 200
    assert response.json() == []


def test_get_missing_user(client):
    response = client.get("/api/v1/users/999")

    assert response.status_code == 404
