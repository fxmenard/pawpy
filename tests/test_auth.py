import json
import time
from urllib.parse import parse_qs, urlparse

import pytest
import responses

from pypaw import OAuthAuthorizationCode, PAWAuthenticationException, PAWService

TOKEN_URL = "https://paw.example.com/oauth2/token"


def make(tmp_path=None, **kw):
    cache = tmp_path / "token.json" if tmp_path else None
    return OAuthAuthorizationCode("https://paw.example.com", "cid", "secret", token_cache=cache, **kw)


def test_authorization_url_has_scope_state_and_pkce():
    url = make().build_authorization_url("st", "challenge")
    q = parse_qs(urlparse(url).query)
    assert url.startswith("https://paw.example.com/oauth2/authorize?")
    assert q["scope"] == ["v0userContext"] and q["state"] == ["st"]
    assert q["code_challenge_method"] == ["S256"]


@responses.activate
def test_exchange_code_and_cache(tmp_path):
    responses.post(TOKEN_URL, json={"access_token": "A", "refresh_token": "R", "expires_in": 3600})
    auth = make(tmp_path)
    auth.exchange_code("code123", "verifier")
    assert auth.get_token() == "A"
    body = parse_qs(responses.calls[0].request.body)
    assert body["grant_type"] == ["authorization_code"] and body["code_verifier"] == ["verifier"]
    # a new provider reads the cache and does not prompt
    assert make(tmp_path).get_token() == "A"


@responses.activate
def test_refresh_when_expired(tmp_path):
    (tmp_path / "token.json").write_text(
        json.dumps({"access_token": "old", "refresh_token": "R", "expires_at": time.time() - 10})
    )
    responses.post(TOKEN_URL, json={"access_token": "new", "expires_in": 3600})
    auth = make(tmp_path)
    assert auth.get_token() == "new"
    assert auth._token["refresh_token"] == "R"


@responses.activate
def test_token_error_raises():
    responses.post(TOKEN_URL, status=400, json={"error": "invalid_grant"})
    with pytest.raises(PAWAuthenticationException):
        make().exchange_code("bad")


def test_service_requires_exactly_one_auth():
    with pytest.raises(ValueError):
        PAWService("paw.example.com")
    with pytest.raises(ValueError):
        PAWService("paw.example.com", access_token="t", api_key="k")
