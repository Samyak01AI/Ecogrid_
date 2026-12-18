"""Exercise the standalone image without the backend's optional ML packages."""
import runpy
import sys
from pathlib import Path

from fastapi.testclient import TestClient


def test_standalone_prediction(monkeypatch, tmp_path):
    script = tmp_path / "main.py"
    script.write_bytes(Path(__file__).with_name("main.py").read_bytes())
    monkeypatch.delenv("MODEL_API_KEY", raising=False)
    monkeypatch.setitem(sys.modules, "joblib", None)
    monkeypatch.setitem(sys.modules, "pandas", None)
    client = TestClient(runpy.run_path(str(script))["app"])
    health = client.get("/health").json()
    assert health["ok"]
    cell = {
        "id": "A01", "row": 0, "col": 0, "lat": 12.93, "lng": 77.62,
        "landUse": "plaza", "surfaceType": "paved", "existingGreenCover": 0.1,
    }
    response = client.post("/predict", json={"studyId": "example", "cells": [cell]})
    assert response.status_code == 200
    assert response.json()["modelVersion"] == health["modelVersion"]
    assert response.json()["predictions"][0]["heat"] == 0.625
