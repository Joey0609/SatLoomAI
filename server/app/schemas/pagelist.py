from __future__ import annotations

from pydantic import BaseModel, Field


class PagelistResponse(BaseModel):
    total: int
    titles: list[str]
    cache_valid: bool
    cached_at: str | None = None


class CheckPagenameRequest(BaseModel):
    text: str = Field(..., min_length=1, description="要检查的文本内容")


CHECK_PAGENAME_NOTE = (
    "以下匹配结果基于站内已有词条名称的字面命中，仅供参考，不会自动补全 [[...]]。"
    "未匹配到的词条请勿添加 [[]]；已匹配到的词条也请结合上下文语义决定是否添加超链接"
    "（同段落内同一词条仅首次出现时加链接）。"
)


class CheckPagenameResponse(BaseModel):
    total: int
    matched_titles: list[str]
    note: str = Field(default=CHECK_PAGENAME_NOTE, description="使用提示（仅供参考，不自动补全）")
