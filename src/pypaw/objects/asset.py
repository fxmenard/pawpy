from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from pypaw.objects.base import PAWObject


@dataclass
class Asset(PAWObject):
    """A Workspace content item: book, view, folder, ..."""

    id: Optional[str] = None
    name: Optional[str] = None
    type: Optional[str] = None
    path: Optional[str] = None
    owner: Optional[str] = None
    created: Optional[str] = None
    modified: Optional[str] = None

    ALIASES = {
        "created": ("created", "createdAt", "creationDate"),
        "modified": ("modified", "updatedAt", "lastModified", "modificationDate"),
        "owner": ("owner", "ownerName", "createdBy"),
    }

    @property
    def is_folder(self) -> bool:
        return (self.type or "").lower() == "folder"

    @property
    def is_book(self) -> bool:
        return (self.type or "").lower() in ("book", "dashboard")
