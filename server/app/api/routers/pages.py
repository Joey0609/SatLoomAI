from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_wiki_manager
from app.core.logging import log_info, log_error, log_ok
from app.schemas.common import OkResponse
from app.schemas.pages import (
    PageContent,
    PageCreateRequest,
    PageDeleteRequest,
    PageRevisionDetail,
    PageRevisionsResponse,
    PageUpdateRequest,
    RevisionCompareResponse,
)
from app.services.pages import (
    compare_revisions,
    create_page,
    delete_page,
    get_page_content,
    get_page_revisions,
    get_revision_detail,
    update_page,
)
from app.wiki.client import WikiClientManager

router = APIRouter(prefix="/v1/pages", tags=["pages"])
revisions_router = APIRouter(prefix="/v1/revisions", tags=["revisions"])


@router.get("/{title}/revisions", response_model=PageRevisionsResponse)
def list_revisions(
    title: str,
    limit: int = Query(20, ge=1, le=500),
    continue_token: str | None = Query(None, alias="continue"),
    dir: Literal["older", "newer"] = Query("older"),
    include_content: bool = Query(False),
    wiki: WikiClientManager = Depends(get_wiki_manager),
):
    log_info("PAGE", "查询页面修订历史", f"title=\"{title}\" limit={limit} dir={dir} include_content={include_content}")
    try:
        result = get_page_revisions(
            wiki,
            title=title,
            limit=limit,
            continue_token=continue_token,
            direction=dir,
            include_content=include_content,
        )
        log_ok("PAGE", "查询页面修订历史完成", f"title=\"{title}\" exists={result.exists} count={len(result.items)}")
        return result
    except Exception as exc:
        log_error("PAGE", "查询页面修订历史失败", f"title=\"{title}\" error={exc}")
        raise


@revisions_router.get("/compare", response_model=RevisionCompareResponse)
def compare(
    from_rev: int = Query(..., ge=1),
    to_rev: int = Query(..., ge=1),
    wiki: WikiClientManager = Depends(get_wiki_manager),
):
    log_info("PAGE", "对比修订版本", f"from_rev={from_rev} to_rev={to_rev}")
    try:
        result = compare_revisions(wiki, from_rev=from_rev, to_rev=to_rev)
        log_ok("PAGE", "对比修订版本完成", f"from_rev={from_rev} to_rev={to_rev} diff_len={len(result.diff)}")
        return result
    except Exception as exc:
        log_error("PAGE", "对比修订版本失败", f"from_rev={from_rev} to_rev={to_rev} error={exc}")
        raise


@revisions_router.get("/{revid}", response_model=PageRevisionDetail)
def read_revision(revid: int, wiki: WikiClientManager = Depends(get_wiki_manager)):
    log_info("PAGE", "读取修订版本", f"revid={revid}")
    try:
        result = get_revision_detail(wiki, revid=revid)
        log_ok("PAGE", "读取修订版本完成", f"revid={revid} title=\"{result.title}\" text_len={len(result.text)}")
        return result
    except Exception as exc:
        log_error("PAGE", "读取修订版本失败", f"revid={revid} error={exc}")
        raise


@router.get("/{title}", response_model=PageContent)
def read_page(title: str, wiki: WikiClientManager = Depends(get_wiki_manager)):
    log_info("PAGE", f"读取页面", f"title=\"{title}\"")
    try:
        result = get_page_content(wiki, title)
        exists_info = "存在" if result.exists else "不存在"
        text_len = len(result.text) if result.text else 0
        log_ok("PAGE", f"读取页面完成", f"title=\"{title}\" {exists_info} text_len={text_len}")
        return result
    except Exception as exc:
        log_error("PAGE", f"读取页面失败", f"title=\"{title}\" error={exc}")
        raise


@router.post("", response_model=OkResponse)
def create(req: PageCreateRequest, wiki: WikiClientManager = Depends(get_wiki_manager)):
    log_info("PAGE", f"创建页面", f"title=\"{req.title}\" summary=\"{req.summary}\" minor={req.minor} bot={req.bot}")
    try:
        create_page(
            wiki,
            title=req.title,
            text=req.text,
            summary=req.summary,
            minor=req.minor,
            bot=req.bot,
        )
        log_ok("PAGE", f"创建页面成功", f"title=\"{req.title}\"")
        return OkResponse()
    except Exception as exc:
        log_error("PAGE", f"创建页面失败", f"title=\"{req.title}\" error={exc}")
        raise


@router.put("/{title}", response_model=OkResponse)
def update(title: str, req: PageUpdateRequest, wiki: WikiClientManager = Depends(get_wiki_manager)):
    log_info("PAGE", f"修改页面", f"title=\"{title}\" summary=\"{req.summary}\" minor={req.minor} bot={req.bot}")
    try:
        update_page(
            wiki,
            title=title,
            text=req.text,
            summary=req.summary,
            minor=req.minor,
            bot=req.bot,
        )
        log_ok("PAGE", f"修改页面成功", f"title=\"{title}\"")
        return OkResponse()
    except Exception as exc:
        log_error("PAGE", f"修改页面失败", f"title=\"{title}\" error={exc}")
        raise


@router.delete("/{title}", response_model=OkResponse)
def delete(title: str, req: PageDeleteRequest, wiki: WikiClientManager = Depends(get_wiki_manager)):
    log_info("PAGE", f"删除页面", f"title=\"{title}\" reason=\"{req.reason}\"")
    try:
        delete_page(wiki, title=title, reason=req.reason)
        log_ok("PAGE", f"删除页面成功", f"title=\"{title}\"")
        return OkResponse()
    except Exception as exc:
        log_error("PAGE", f"删除页面失败", f"title=\"{title}\" error={exc}")
        raise
