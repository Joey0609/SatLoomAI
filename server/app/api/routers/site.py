from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_wiki_manager
from app.core.logging import log_info, log_error, log_ok
from app.schemas.site import RecentChangesResponse
from app.services.site import list_recent_changes
from app.wiki.client import WikiClientManager

router = APIRouter(prefix="/v1/site", tags=["site"])


@router.get("/info")
def site_info(wiki: WikiClientManager = Depends(get_wiki_manager)):
    log_info("SITE", "获取站点信息")
    try:
        result = wiki.api(
            "query",
            meta="siteinfo",
            siprop="general|namespaces|namespacealiases|statistics",
        )
        general = result.get("query", {}).get("general", {})
        sitename = general.get("sitename", "?")
        lang = general.get("lang", "?")
        stats = general.get("statistics", {})
        pages_count = stats.get("pages", "?")
        log_ok("SITE", "获取站点信息完成", f"sitename=\"{sitename}\" lang={lang} pages={pages_count}")
        return result
    except Exception as exc:
        log_error("SITE", "获取站点信息失败", f"error={exc}")
        raise


@router.get("/recentchanges", response_model=RecentChangesResponse)
def recent_changes(
    limit: int = Query(50, ge=1, le=500),
    continue_token: str | None = Query(None, alias="continue"),
    namespace: int | None = Query(None, ge=0),
    wiki: WikiClientManager = Depends(get_wiki_manager),
):
    log_info("SITE", "查询站点最近更改", f"limit={limit} namespace={namespace} continue={continue_token!r}")
    try:
        result = list_recent_changes(
            wiki,
            limit=limit,
            continue_token=continue_token,
            namespace=namespace,
        )
        log_ok("SITE", "查询站点最近更改完成", f"count={len(result.items)} continue_next={result.continue_token!r}")
        return result
    except Exception as exc:
        log_error("SITE", "查询站点最近更改失败", f"error={exc}")
        raise
