from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from pypaw.objects.base import PAWObject


@dataclass
class Database(PAWObject):
    """A TM1 database as PAW lists it."""

    name: Optional[str] = None
    display_name: Optional[str] = None
    state: Optional[str] = None
    http_port: Optional[int] = None
    using_ssl: Optional[bool] = None
    agent_id: Optional[str] = None
    agent_version: Optional[str] = None

    ALIASES = {
        "name": ("server_name", "name", "serverName"),
        "display_name": ("display_name", "displayName"),
        "state": ("server_status", "state", "status"),
        "http_port": ("http_port_number", "httpPortNumber"),
        "using_ssl": ("using_ssl", "usingSSL"),
        "agent_id": ("agent_id",),
        "agent_version": ("agent_version",),
    }

    @property
    def is_running(self) -> bool:
        return (self.state or "").lower() == "running"
