from __future__ import annotations

from pydantic import BaseModel


class RecentChangeItem(BaseModel):
    type: str
    ns: int
    title: str
    pageid: int | None = None
    revid: int | None = None
    old_revid: int | None = None
    timestamp: str
    user: str = ""
    comment: str = ""
    oldlen: int | None = None
    newlen: int | None = None
    minor: bool = False


class RecentChangesResponse(BaseModel):
    items: list[RecentChangeItem]
    continue_token: str | None = None
