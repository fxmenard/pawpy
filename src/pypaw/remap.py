"""Find and rewrite TM1 instance (database) names inside Workspace asset JSON.

A book, dashboard or view references the TM1 databases it reads from somewhere in
its JSON specification. These helpers walk the whole document, so they work without
knowing the (undocumented) layout of each asset type.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Callable, Iterable, Iterator, List, Tuple, Union

JsonPath = Tuple[Union[str, int], ...]


@dataclass(frozen=True)
class Reference:
    """One string in the asset JSON that mentions an instance name."""

    path: JsonPath
    value: str
    instance: str

    @property
    def path_str(self) -> str:
        out = "$"
        for part in self.path:
            out += f"[{part}]" if isinstance(part, int) else f".{part}"
        return out


def walk_strings(obj: Any, path: JsonPath = ()) -> Iterator[Tuple[JsonPath, str]]:
    """Yield ``(path, value)`` for every string value (and dict key) in a JSON document."""
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for key, value in obj.items():
            yield path + (f"<key:{key}>",), key
            yield from walk_strings(value, path + (key,))
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from walk_strings(value, path + (i,))


@lru_cache(maxsize=1024)
def _name_pattern(name: str) -> "re.Pattern[str]":
    # an instance name as a whole token: not glued to other letters, digits or underscores
    return re.compile(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", re.IGNORECASE)


def find_instance_references(spec: Any, instances: Iterable[str]) -> List[Reference]:
    """Every string in ``spec`` that mentions one of ``instances`` (case-insensitive, whole token)."""
    patterns = [(name, _name_pattern(name)) for name in sorted(set(instances), key=len, reverse=True) if name]
    found = []
    for path, value in walk_strings(spec):
        for name, pattern in patterns:
            if pattern.search(value):
                found.append(Reference(path, value, name))
                break
    return found


def rewrite_strings(obj: Any, func: Callable[[str], str], rewrite_keys: bool = True) -> Any:
    """A copy of ``obj`` where every string value (and, optionally, dict key) went through ``func``."""
    if isinstance(obj, str):
        return func(obj)
    if isinstance(obj, dict):
        return {(func(k) if rewrite_keys else k): rewrite_strings(v, func, rewrite_keys) for k, v in obj.items()}
    if isinstance(obj, list):
        return [rewrite_strings(v, func, rewrite_keys) for v in obj]
    return obj


# location analysis ------------------------------------------------------------------
#: key names that usually hold a TM1 instance (database) name in asset JSON
SERVER_KEY = re.compile(r"server|database|datasource|instance|^db$|dbname", re.IGNORECASE)
_GENERATED_ID = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"  # UUID
    r"|(?=[0-9a-f]*[0-9])[0-9a-f]{8,}(?:_[0-9a-f]+)*",  # long hex run, e.g. 0000019a2b3c4d5e_00000000
    re.IGNORECASE,
)


def fold_path(path: JsonPath) -> str:
    """A location pattern for ``path``: list indexes become ``[*]``, generated ids ``<id>``.

    ``("tm1", "sync", "values", "sheet_model0000019a2b3c4d5e_00000000", 0, "serverName")``
    folds to ``$.tm1.sync.values.sheet_model<id>[*].serverName``.
    """
    out = "$"
    for part in path:
        if isinstance(part, int):
            out += "[*]"
        else:
            out += "." + _GENERATED_ID.sub("<id>", part)
    return out


def server_like_values(obj: Any, path: JsonPath = ()) -> Iterator[Tuple[JsonPath, str]]:
    """Yield ``(path, value)`` for string values under keys that look like a server reference."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(value, str) and SERVER_KEY.search(str(key)):
                yield path + (key,), value
            yield from server_like_values(value, path + (key,))
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from server_like_values(value, path + (i,))
