"""Public region grids remain usable during a database outage."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError

from app.config import settings
from app.main import _study_cache, app


@pytest.fixture
def offline_client(monkeypatch):
    def unavailable(self):
        raise OperationalError(None, None, OSError("could not translate host name"))

    monkeypatch.setattr(Engine, "connect", unavailable)
    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize("with_cookie", [False, True])
def test_pimpri_grid_survives_database_outage(offline_client, with_cookie):
    if with_cookie:
        offline_client.cookies.set(settings.session_cookie_name, "unverifiable-session")
    response = offline_client.get("/api/studies/study-pimpri/cells")
    assert response.status_code == 200
    data = response.json()
    assert data["study"]["origin"] == [18.625, 73.79]
    assert data["count"] == len(data["cells"]) == 100
    assert offline_client.get("/api/studies/study-pimpri").status_code == 200
    studies = offline_client.get("/api/studies").json()["studies"]
    assert "study-pimpri" in {study["id"] for study in studies}


def test_private_grid_stays_closed_during_database_outage(offline_client, monkeypatch):
    monkeypatch.setitem(_study_cache, "study-private", {
        **_study_cache["study-pimpri"], "id": "study-private", "is_public": False,
    })
    response = offline_client.get("/api/studies/study-private/cells")
    assert response.status_code == 503
    assert "cells" not in response.json()
    assert "could not translate" not in response.text
