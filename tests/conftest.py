import pytest

from pypaw import PAWService

HOST = "paw.example.com"
API = f"https://{HOST}/api/v1"


@pytest.fixture
def paw():
    with PAWService(HOST, access_token="test-token") as service:
        yield service
