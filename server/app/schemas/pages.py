from __future__ import annotations

from pydantic import BaseModel, Field


class PageContent(BaseModel):
    title: str
    text: str
    exists: bool


class PageCreateRequest(BaseModel):
    title: str = Field(..., description="页面标题（不含命名空间前缀也可）")
    text: str
    summary: str = "create via SatLoomAI"
    minor: bool = False
    bot: bool = True


class PageUpdateRequest(BaseModel):
    text: str
    summary: str = "update via SatLoomAI"
    minor: bool = False
    bot: bool = True


class PageDeleteRequest(BaseModel):
    reason: str = "delete via SatLoomAI"


class PageRevisionItem(BaseModel):
    revid: int
    parentid: int | None = None
    timestamp: str
    user: str = ""
    comment: str = ""
    size: int | None = None
    minor: bool = False
    content: str | None = None


class PageRevisionsResponse(BaseModel):
    title: str
    exists: bool
    items: list[PageRevisionItem]
    continue_token: str | None = None


class PageRevisionDetail(BaseModel):
    title: str
    revid: int
    parentid: int | None = None
    timestamp: str
    user: str = ""
    comment: str = ""
    size: int | None = None
    minor: bool = False
    text: str


class RevisionCompareResponse(BaseModel):
    from_revid: int
    to_revid: int
    from_title: str
    to_title: str
    diff: str
