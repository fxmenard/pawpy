"""TM1 database management through PAW (PAW 2.1.24+ / 3.1.11+)."""

from __future__ import annotations

from typing import Any, List

from pypaw.objects import Database
from pypaw.rest import odata_quote
from pypaw.services.base import ObjectService, value_list

BACKUP_TYPES = ("MANUAL", "AUTO")


class DatabaseService(ObjectService):
    """``/api/v1/databases``: list, start, stop, restart; create/delete and backups for TM1 12."""

    base_path = "databases"

    def get_all(self) -> List[Database]:
        return [Database.from_dict(d) for d in self._flatten(self._rest.GET(self._path()).json())]

    @staticmethod
    def _flatten(payload) -> List[dict]:
        """PAW groups databases by admin agent: ``{agent_id: {agent_version, servers: [...]}}``."""
        items = value_list(payload)
        if items or not isinstance(payload, dict):
            return items
        result = []
        for agent_id, agent in payload.items():
            if isinstance(agent, dict) and isinstance(agent.get("servers"), list):
                for server in agent["servers"]:
                    result.append({"agent_id": agent_id, "agent_version": agent.get("agent_version"), **server})
        return result

    def get_all_names(self) -> List[str]:
        return [d.name for d in self.get_all() if d.name]

    def _action(self, database: str, action: str) -> Any:
        response = self._rest.POST(self._path(f"servers('{odata_quote(database)}')/{action}"))
        return response.json() if response.content else None

    def start(self, database: str) -> Any:
        return self._action(database, "start")

    def stop(self, database: str) -> Any:
        return self._action(database, "stop")

    def restart(self, database: str) -> Any:
        return self._action(database, "restart")

    # TM1 12 only -------------------------------------------------------------------------
    def create(self, database: str, **settings) -> Any:
        response = self._rest.POST(self._path("v12db"), json={"name": database, **settings})
        return response.json() if response.content else None

    def delete(self, database: str) -> None:
        self._rest.DELETE(self._path(f"v12db('{odata_quote(database)}')"))

    def create_backup(self, database: str, **options) -> Any:
        response = self._rest.POST(self._path(f"v12db('{odata_quote(database)}')/backup"), json=options or None)
        return response.json() if response.content else None

    def get_backups(self, database: str, backup_type: str = "MANUAL") -> List[dict]:
        backup_type = backup_type.upper()
        if backup_type not in BACKUP_TYPES:
            raise ValueError(f"backup_type must be one of {BACKUP_TYPES}")
        return value_list(self._rest.GET(self._path(f"v12db('{odata_quote(database)}')/backups/{backup_type}")).json())
