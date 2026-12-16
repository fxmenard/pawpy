import re

import pytest
import responses

from pypaw.services.tm1 import tm1_base_url

TM1 = pytest.importorskip("TM1py")


def test_tm1_base_url(paw):
    assert tm1_base_url(paw.rest, "Planning Sample") == "https://paw.example.com/api/v1/tm1/Planning%20Sample/api/v1"


@responses.activate
def test_tm1_service_uses_paw_token(paw):
    responses.get(re.compile(r"https://paw\.example\.com/api/v1/tm1/Sales/api/v1/.*"), body="12.5.0")
    tm1 = paw.tm1("Sales")
    assert tm1.version.startswith("12")
    assert all(c.request.headers["Authorization"] == "Bearer test-token" for c in responses.calls)
