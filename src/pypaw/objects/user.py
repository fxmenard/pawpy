from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from pypaw.objects.base import PAWObject


@dataclass
class User(PAWObject):
    id: Optional[str] = None
    login_id: Optional[str] = None
    name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    state: Optional[str] = None

    ALIASES = {
        "login_id": ("loginId", "login", "userName"),
        "name": ("name", "displayName", "fullName"),
    }


@dataclass
class Group(PAWObject):
    id: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
