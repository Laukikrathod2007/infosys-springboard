"""Shared test setup.

Tests run against throwaway databases and folders, so they never add cases, uploads or users to
the databases used by `python run_local.py`. The environment is set before any app module is
imported, because settings are read once at import time.
"""

import os
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="cc-tests-"))
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP / 'clinical.db').as_posix()}"
os.environ["AUTH_DATABASE_URL"] = f"sqlite:///{(_TMP / 'auth.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(_TMP / "uploads")
os.environ["OVERLAY_DIR"] = str(_TMP / "overlays")
os.environ["REPORTS_DIR"] = str(_TMP / "reports")

import pytest  # noqa: E402

from backend.app.api.v1.auth import seed_default_users  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def seed_test_accounts():
    seed_default_users()
