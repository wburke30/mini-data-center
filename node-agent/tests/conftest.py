import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

os.environ["SUPERVISOR_TO_NODE_TOKEN"] = "test-token"
os.environ["NODE_ID"] = "node-test"

from app.core.config import get_settings
from app.main import app

get_settings.cache_clear()


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client
