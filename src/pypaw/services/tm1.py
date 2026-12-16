"""Bridge to TM1py: talk to a TM1 database through PAW with the same credentials.

PAW relays the TM1 REST API at ``/api/v1/tm1/<database>/api/v1``. TM1py (2.7+)
accepts a ``base_url`` and an ``access_token`` callable, so the full TM1py API
(cubes, dimensions, processes, MDX, ...) works over PAW's OAuth session.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pypaw.auth import ApiKeyAuth, SessionLogin
from pypaw.rest import RestService

if TYPE_CHECKING:  # pragma: no cover
    from TM1py import TM1Service


def tm1_base_url(rest: RestService, database: str) -> str:
    from urllib.parse import quote

    return f"{rest.api_root}/tm1/{quote(database, safe='')}/api/v1"


def connect_tm1(rest: RestService, database: str, **tm1py_kwargs) -> "TM1Service":
    try:
        from TM1py import TM1Service
    except ImportError as e:  # pragma: no cover
        raise ImportError("TM1py is required for this feature: pip install 'pypaw[tm1py]'") from e

    if isinstance(rest.auth, SessionLogin):
        raise NotImplementedError(
            "The TM1py bridge needs OAuth, a bearer token or an API key; session login is not supported yet"
        )
    kwargs = {"base_url": tm1_base_url(rest, database), "verify": rest._s.verify}
    if isinstance(rest.auth, ApiKeyAuth):
        kwargs.update(user="apikey", password=rest.auth.api_key)
    else:
        kwargs["access_token"] = rest.auth.get_token
    kwargs.update(tm1py_kwargs)
    return TM1Service(**kwargs)
