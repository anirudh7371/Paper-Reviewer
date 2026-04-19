"""Test configuration and fixtures."""

import pytest
import os


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Setup test environment variables."""
    os.environ["GOOGLE_API_KEY"] = "test-key-not-used"
    os.environ["APP_ENV"] = "testing"
    os.environ["CHROMA_PERSIST_DIRECTORY"] = "./test_chroma_db"
    os.environ["LOG_LEVEL"] = "ERROR"  # Reduce noise in tests
