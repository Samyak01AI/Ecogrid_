"""Keep the test suite independent of the developer's database, keys and models."""
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings
from app.ml import tree_suitability
from app.models.database import init_db
from app.services.grok_pool import grok_pool


@pytest.fixture(scope="session", autouse=True)
def test_environment(tmp_path_factory):
    root = tmp_path_factory.mktemp("ecogrid")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(settings, "database_url", f"sqlite:///{(root / 'test.db').as_posix()}")
        patch.setattr(settings, "public_https", False)
        patch.setattr(settings, "environment", "test")
        patch.setattr(settings, "smtp_host", None)
        patch.setattr(settings, "seed_admin_password", None)
        for name in ("grok_api_keys", "xai_api_key", *(f"grok_api_key_{i}" for i in range(1, 6))):
            patch.setattr(settings, name, None)
        patch.setattr(grok_pool, "keys", [])

        # The benchmarking tests force retraining even when the models exist.
        models = root / "saved_models"
        shutil.copytree(tree_suitability.MODEL_DIR, models)
        patch.setattr(tree_suitability, "MODEL_DIR", models)
        for name in ("CLASSIFIER_PATH", "REGRESSOR_PATH", "BENCHMARK_PATH", "METADATA_PATH"):
            patch.setattr(tree_suitability, name, models / getattr(tree_suitability, name).name)
        init_db()
        yield
