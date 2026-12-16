"""User and group administration (PAW 2.1.25+ / 3.1.12+)."""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from pypaw.objects import Group, User
from pypaw.services.base import ObjectService, value_list


class UserService(ObjectService):
    base_path = "useradmin"

    def get_all(self, filter: Optional[str] = None, page_size: int = 100) -> List[User]:
        params = {"$filter": filter} if filter else None
        return [User.from_dict(u) for u in self._paginate(self._path("users"), params, page_size)]

    def get(self, user_id: str) -> User:
        return User.from_dict(self._rest.GET(self._path(f"users/{user_id}")).json())

    def get_current(self) -> User:
        return User.from_dict(self._rest.GET(self._path("users/me")).json())

    def get_groups(self, user_id: str) -> List[Group]:
        return [Group.from_dict(g) for g in value_list(self._rest.GET(self._path(f"users/{user_id}/groups")).json())]

    def create(self, login_id: str, role: str = "Analyst", **attributes) -> Any:
        body = {"loginId": login_id, "role": role, **attributes}
        response = self._rest.POST(self._path("users"), json=body)
        return response.json() if response.content else None

    def update(self, user_id: str, **attributes) -> None:
        self._rest.PATCH(self._path(f"users/{user_id}"), json=attributes)

    def delete(self, user_id: str) -> None:
        self._rest.DELETE(self._path(f"users/{user_id}"))

    def bulk_create(self, users: Iterable[Dict[str, Any]]) -> Any:
        response = self._rest.POST(self._path("users/bulk"), json=list(users))
        return response.json() if response.content else None


class GroupService(ObjectService):
    base_path = "useradmin"

    def get_all(self, filter: Optional[str] = None, page_size: int = 100) -> List[Group]:
        params = {"$filter": filter} if filter else None
        return [Group.from_dict(g) for g in self._paginate(self._path("groups"), params, page_size)]

    def get(self, group_id: str) -> Group:
        return Group.from_dict(self._rest.GET(self._path(f"groups/{group_id}")).json())

    def get_users(self, group_id: str) -> List[User]:
        return [User.from_dict(u) for u in value_list(self._rest.GET(self._path(f"groups/{group_id}/users")).json())]

    def create(self, name: str, description: str = "", **attributes) -> Any:
        response = self._rest.POST(self._path("groups"), json={"name": name, "description": description, **attributes})
        return response.json() if response.content else None

    def update(self, group_id: str, **attributes) -> None:
        self._rest.PATCH(self._path(f"groups/{group_id}"), json=attributes)

    def delete(self, group_id: str) -> None:
        self._rest.DELETE(self._path(f"groups/{group_id}"))

    def add_users(self, group_id: str, user_ids: Iterable[str]) -> None:
        self._rest.POST(self._path(f"groups/{group_id}/users"), json={"ids": list(user_ids)})

    def remove_user(self, group_id: str, user_id: str) -> None:
        self._rest.DELETE(self._path(f"groups/{group_id}/users/{user_id}"))
