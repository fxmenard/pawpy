from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from pypaw.objects.base import PAWObject


@dataclass
class Database(PAWObject):
    """A TM1 database as PAW lists it."""

    name: Optional[str] = None
    state: Optional[str] = None
    version: Optional[str] = None

    ALIASES = {
        "name": ("name", "Name", "serverName"),
        "state": ("state", "status", "State"),
        "version": ("version", "productVersion"),
    }
