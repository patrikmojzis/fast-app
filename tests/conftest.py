"""Pytest configuration and shared fixtures for FastApp tests."""

import os
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio


@pytest.fixture(autouse=True)
def _secret_key_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SECRET_KEY", "test-secret-key")


@pytest.fixture
def sample_data():
    """Provide sample data for tests."""
    return {
        "name": "Jane Doe",
        "email": "jane@example.com",
        "company": "ACME",
    }


@pytest.fixture
def mock_database():
    """Mock database fixture placeholder."""
    pass


# Configure pytest-asyncio
pytest_plugins = ['pytest_asyncio']


@pytest_asyncio.fixture
async def mongo_test_env(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[None]:
    """Close the client on the same event loop that opened it."""
    from fast_app.database.mongo import clear

    uri = os.getenv("FAST_APP_TEST_MONGO_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("MONGO_URI", uri)
    monkeypatch.setenv("TEST_ENV", "1")
    await clear()
    try:
        yield
    finally:
        await clear()
