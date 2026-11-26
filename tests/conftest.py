"""Shared test setup for isolated local integration tests."""

import pytest

from backend.app.api.v1.auth import seed_default_users


@pytest.fixture(scope="session", autouse=True)
def seed_test_accounts():
    seed_default_users()
