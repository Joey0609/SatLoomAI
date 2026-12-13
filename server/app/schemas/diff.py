from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class DiffStats(BaseModel):
    added_lines: int = 0
    removed_lines: int = 0
    changed_blocks: int = 0
    original_lines: int = 0
    modified_lines: int = 0
    original_chars: int = 0
    modified_chars: int = 0


class DiffSessionCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, description="目标 Wiki 词条标题")
    modified_text: str = Field(..., description="修改后的完整 Wikitext")
    original_text: str | None = Field(
        default=None,
        description="原版 Wikitext；省略时自动从 Wiki 拉取当前页面内容",
    )
    mode: Literal["update", "create"] | None = Field(
        default=None,
        description="提交模式（update 或 create）；省略时自动判断",
    )
    summary: str = Field(default="", description="默认编辑摘要")
    minor: bool = Field(default=False, description="是否为小编辑")
    bot: bool = Field(default=False, description="是否标记为机器人编辑")
    open_browser: bool = Field(default=True, description="创建后是否自动在默认浏览器打开对比页")


class DiffSessionCreateResponse(BaseModel):
    session_id: str
    url: str
    title: str
    mode: Literal["update", "create"]
    stats: DiffStats


class DiffSessionSummaryItem(BaseModel):
    session_id: str
    url: str
    title: str
    mode: Literal["update", "create"]
    status: Literal["pending", "submitted"]
    summary: str
    created_at: str
    submitted_at: str | None = None
    stats: DiffStats


class DiffSessionListResponse(BaseModel):
    items: list[DiffSessionSummaryItem]


class DiffSessionDetail(BaseModel):
    session_id: str
    title: str
    mode: Literal["update", "create"]
    original_text: str
    modified_text: str
    summary: str
    minor: bool
    bot: bool
    status: Literal["pending", "submitted"]
    created_at: str
    submitted_at: str | None = None
    wiki_url: str
    stats: DiffStats


class DiffSubmitRequest(BaseModel):
    modified_text: str = Field(..., description="最终确认提交的完整 Wikitext")
    summary: str = Field(default="", description="编辑摘要")
    minor: bool = Field(default=False, description="是否为小编辑")
    bot: bool = Field(default=False, description="是否标记为机器人编辑")
    mode: Literal["update", "create"] | None = Field(default=None, description="可选覆盖提交模式")


class DiffSubmitResponse(BaseModel):
    ok: bool = True
    session_id: str
    title: str
    mode: Literal["update", "create"]
    submitted_at: str
    wiki_url: str
