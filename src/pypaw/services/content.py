"""Workspace content: books, views, folders (PAW 2.1.21+ / 3.1.8+)."""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from pypaw.objects import Asset
from pypaw.rest import odata_quote
from pypaw.services.base import ObjectService, value_list


class ContentService(ObjectService):
    """``/api/v1/content``: list, read, create, update and delete Workspace assets.

    Paths take the form PAW shows in its UI: ``shared``, ``shared/Finance``,
    ``.personal/...``.
    """

    base_path = "content"

    # read ---------------------------------------------------------------------------
    def get(self, asset_id: str, include_content: bool = False) -> Asset:
        path = self._path(f"assets('{odata_quote(asset_id)}')")
        params = {"$expand": "content"} if include_content else None
        return Asset.from_dict(self._rest.GET(path, params=params).json())

    def get_by_path(self, path: str, include_content: bool = False) -> Asset:
        url = self._path(f"assets(path='{odata_quote(path)}')")
        params = {"$expand": "content"} if include_content else None
        return Asset.from_dict(self._rest.GET(url, params=params).json())

    def get_content(self, asset_id: str) -> Any:
        """The full specification of a book or view (JSON)."""
        return self._rest.GET(self._path(f"assets('{odata_quote(asset_id)}')/content")).json()

    def get_children(
        self, folder_path: str = "shared", asset_type: Optional[str] = None, recursive: bool = False
    ) -> List[Asset]:
        url = self._path(f"assets(path='{odata_quote(folder_path)}')/assets")
        params = {"$filter": f"type eq '{asset_type}'"} if asset_type and not recursive else None
        children = [Asset.from_dict(a) for a in value_list(self._rest.GET(url, params=params).json())]
        if not recursive:
            return children
        result = []
        for child in children:
            if not asset_type or (child.type or "").lower() == asset_type.lower():
                result.append(child)
            if child.is_folder:
                sub = f"{folder_path.rstrip('/')}/{child.name}"
                result.extend(self.get_children(sub, asset_type, recursive=True))
        return result

    def get_books(self, folder_path: str = "shared", recursive: bool = False) -> List[Asset]:
        return self.get_children(folder_path, "book", recursive)

    def get_views(self, folder_path: str = "shared", recursive: bool = False) -> List[Asset]:
        return self.get_children(folder_path, "tm1view", recursive)

    def exists(self, path: str) -> bool:
        return self._exists(self._path(f"assets(path='{odata_quote(path)}')"))

    def get_asset_types(self) -> List[Dict[str, Any]]:
        return value_list(self._rest.GET(self._path("assettypes")).json())

    def get_permissions(self, asset_id: str, effective: bool = False) -> Any:
        suffix = "effectivepermissions" if effective else "permissions"
        return self._rest.GET(self._path(f"assets('{odata_quote(asset_id)}')/{suffix}")).json()

    # write ----------------------------------------------------------------------------
    def create(self, name: str, asset_type: str, parent_path: str = "shared", content: Any = None, **extra) -> Asset:
        body = {"name": name, "type": asset_type, "path": parent_path, **extra}
        if content is not None:
            body["content"] = content
        response = self._rest.POST(self._path("assets"), json=body)
        return Asset.from_dict(response.json()) if response.content else Asset(name=name, type=asset_type)

    def create_folder(self, name: str, parent_path: str = "shared") -> Asset:
        return self.create(name, "folder", parent_path)

    def update(self, asset_id: str, asset_type: str, content: Any = None, **properties) -> None:
        body = dict(properties)
        if content is not None:
            body["content"] = content
        url = self._path(f"assets(id='{odata_quote(asset_id)}',type='{odata_quote(asset_type)}')")
        self._rest.PUT(url, json=body)

    def delete(self, asset_id: str) -> None:
        self._rest.DELETE(self._path(f"assets('{odata_quote(asset_id)}')"))

    def delete_by_path(self, path: str) -> None:
        self._rest.DELETE(self._path(f"assets(path='{odata_quote(path)}')"))

    def bulk_delete(self, asset_ids: Iterable[str]) -> Any:
        response = self._rest.POST(self._path("bulkdelete"), json={"ids": list(asset_ids)})
        return response.json() if response.content else None
