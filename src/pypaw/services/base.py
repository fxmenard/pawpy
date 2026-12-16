"""Parent class of every service, like TM1py's ObjectService."""

from __future__ import annotations

from typing import Any, Dict, Iterator, List, Optional

from pypaw.exceptions import PAWRestException
from pypaw.rest import RestService


def value_list(payload: Any) -> List[Dict[str, Any]]:
    """Extract the list of items from the shapes PAW uses: OData ``value``, ``items``, ``data`` or a bare list."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("value", "items", "data", "results", "users", "groups", "assets", "databases"):
            if isinstance(payload.get(key), list):
                return payload[key]
    return []


class ObjectService:
    #: path of this service's resources under ``/api/v1`` (overridable per instance)
    base_path: str = ""

    def __init__(self, rest: RestService, base_path: Optional[str] = None):
        self._rest = rest
        if base_path is not None:
            self.base_path = base_path

    def _path(self, *parts: str) -> str:
        return "/".join(p.strip("/") for p in (self.base_path, *parts) if p)

    def _exists(self, path: str, **kwargs) -> bool:
        try:
            self._rest.GET(path, **kwargs)
            return True
        except PAWRestException as e:
            if e.status_code == 404:
                return False
            raise

    def _paginate(self, path: str, params: Optional[dict] = None, page_size: int = 100) -> Iterator[dict]:
        """Iterate over every item of a paged collection (``$top``/``$skip``)."""
        skip = 0
        while True:
            query = {**(params or {}), "$top": page_size, "$skip": skip}
            items = value_list(self._rest.GET(path, params=query).json())
            yield from items
            if len(items) < page_size:
                return
            skip += page_size
