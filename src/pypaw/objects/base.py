"""Base class for PAW objects: a typed view on the JSON PAW returns."""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from typing import Any, Dict, TypeVar

T = TypeVar("T", bound="PAWObject")


@dataclass
class PAWObject:
    #: the untouched JSON payload, so no field PAW adds is ever lost
    raw: Dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls: type[T], data: Dict[str, Any]) -> T:
        # subclasses may define ALIASES: field name -> candidate JSON keys, first match wins
        aliases = getattr(cls, "ALIASES", {})
        lowered = {k.lower(): v for k, v in data.items()}
        kwargs = {}
        for f in fields(cls):
            if not f.init or f.name == "raw":
                continue
            for key in aliases.get(f.name, (f.name,)):
                if key.lower() in lowered:
                    kwargs[f.name] = lowered[key.lower()]
                    break
        return cls(raw=dict(data), **kwargs)

    def to_dict(self) -> Dict[str, Any]:
        return dict(self.raw)
