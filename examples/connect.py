"""Shared connection helper for the example scripts (reads the same variables as smoke_test.py)."""

import getpass
import os

from pypaw import PAWService


def connect() -> PAWService:
    host = os.environ["PAW_HOST"]
    verify = os.environ.get("PAW_CA_BUNDLE") or True
    if os.environ.get("PAW_USER"):
        return PAWService(
            host,
            user=os.environ["PAW_USER"],
            password=os.environ.get("PAW_PASSWORD") or getpass.getpass(f"Password for {os.environ['PAW_USER']}: "),
            namespace=os.environ.get("PAW_NAMESPACE"),
            verify=verify,
        )
    return PAWService(
        host,
        client_id=os.environ["PAW_CLIENT_ID"],
        client_secret=os.environ.get("PAW_CLIENT_SECRET"),
        token_cache=os.path.expanduser("~/.pypaw/token.json"),
        verify=verify,
    )
