from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_pagelist_service
from app.schemas.pagelist import (
    CheckPagenameRequest,
    CheckPagenameResponse,
    PagelistResponse,
)
from app.services.pagelist import PageListService

router = APIRouter(prefix="/v1", tags=["pagelist"])


@router.get("/pagelist", response_model=PagelistResponse)
def get_pagelist(
    svc: PageListService = Depends(get_pagelist_service),
):
    titles = svc.get_pagelist()
    return PagelistResponse(
        total=len(titles),
        titles=titles,
        cache_valid=svc.cache_valid,
        cached_at=svc.cached_at,
    )


@router.post(
    "/check-pagename",
    response_model=CheckPagenameResponse,
    summary="检测文本中命中的已有词条名（仅供参考）",
    description=(
        "基于 Aho-Corasick 自动机检测文本中命中的站内已有词条名，返回匹配到的词条列表。"
        "结果仅供参考，不会自动补全 [[]]：未匹配到的词条请勿添加 [[]]，"
        "已匹配到的词条应由调用方结合上下文语义判断是否添加超链接。"
    ),
)
def check_pagename(
    req: CheckPagenameRequest,
    svc: PageListService = Depends(get_pagelist_service),
):
    matched = svc.check_pagename(req.text)
    return CheckPagenameResponse(total=len(matched), matched_titles=matched)
