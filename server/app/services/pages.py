from __future__ import annotations

import difflib

from app.core.errors import WikiApiError
from app.schemas.pages import (
    PageContent,
    PageRevisionDetail,
    PageRevisionItem,
    PageRevisionsResponse,
    RevisionCompareResponse,
)
from app.wiki.client import WikiClientManager


def _extract_pages(data: dict) -> list[dict]:
    pages = data.get("query", {}).get("pages", {})
    if isinstance(pages, dict):
        return list(pages.values())
    if isinstance(pages, list):
        return list(pages)
    return []


def _extract_revision_content(rev: dict) -> str | None:
    slots = rev.get("slots")
    if isinstance(slots, dict):
        main = slots.get("main")
        if isinstance(main, dict):
            if "*" in main:
                return str(main["*"])
            if "content" in main:
                return str(main["content"])
    if "*" in rev:
        return str(rev["*"])
    if "content" in rev:
        return str(rev["content"])
    return None


def get_page_content(wiki: WikiClientManager, title: str) -> PageContent:
    exists, text = wiki.page_text(title)
    return PageContent(title=title, text=text, exists=exists)


def create_page(
    wiki: WikiClientManager,
    title: str,
    text: str,
    summary: str,
    minor: bool,
    bot: bool,
) -> None:
    wiki.page_save(title=title, text=text, summary=summary, minor=minor, bot=bot)


def update_page(
    wiki: WikiClientManager,
    title: str,
    text: str,
    summary: str,
    minor: bool,
    bot: bool,
) -> None:
    wiki.page_save(title=title, text=text, summary=summary, minor=minor, bot=bot)


def delete_page(wiki: WikiClientManager, title: str, reason: str) -> None:
    wiki.page_delete(title=title, reason=reason)


def get_page_revisions(
    wiki: WikiClientManager,
    title: str,
    limit: int = 20,
    continue_token: str | None = None,
    direction: str = "older",
    include_content: bool = False,
) -> PageRevisionsResponse:
    data = wiki.page_revisions(
        title=title,
        limit=limit,
        continue_token=continue_token,
        direction=direction,
        include_content=include_content,
    )
    pages = _extract_pages(data)
    if not pages:
        return PageRevisionsResponse(title=title, exists=False, items=[], continue_token=None)

    page_obj = pages[0]
    exists = "missing" not in page_obj
    revs_raw = page_obj.get("revisions", []) if exists else []
    items = [
        PageRevisionItem(
            revid=int(rev["revid"]),
            parentid=int(rev["parentid"]) if rev.get("parentid") is not None else None,
            timestamp=str(rev.get("timestamp", "")),
            user=str(rev.get("user", "")),
            comment=str(rev.get("comment", "")),
            size=int(rev["size"]) if rev.get("size") is not None else None,
            minor="minor" in rev and bool(rev.get("minor", True)),
            content=_extract_revision_content(rev) if include_content else None,
        )
        for rev in revs_raw
        if "revid" in rev
    ]
    next_token = data.get("continue", {}).get("rvcontinue")
    resolved_title = str(page_obj.get("title", title))
    return PageRevisionsResponse(
        title=resolved_title,
        exists=exists,
        items=items,
        continue_token=str(next_token) if next_token else None,
    )


def get_revision_detail(wiki: WikiClientManager, revid: int) -> PageRevisionDetail:
    data = wiki.revision_content(revid=revid)
    if data.get("query", {}).get("badrevids"):
        raise WikiApiError(
            code="revision_not_found",
            message=f"未找到修订版本: {revid}",
            status_code=404,
            details={"revid": revid},
        )

    for page_obj in _extract_pages(data):
        for rev in page_obj.get("revisions", []):
            if int(rev.get("revid", -1)) == revid:
                content = _extract_revision_content(rev)
                return PageRevisionDetail(
                    title=str(page_obj.get("title", "")),
                    revid=revid,
                    parentid=int(rev["parentid"]) if rev.get("parentid") is not None else None,
                    timestamp=str(rev.get("timestamp", "")),
                    user=str(rev.get("user", "")),
                    comment=str(rev.get("comment", "")),
                    size=int(rev["size"]) if rev.get("size") is not None else None,
                    minor="minor" in rev and bool(rev.get("minor", True)),
                    text=content or "",
                )

    raise WikiApiError(
        code="revision_not_found",
        message=f"未找到修订版本: {revid}",
        status_code=404,
        details={"revid": revid},
    )


def compare_revisions(wiki: WikiClientManager, from_rev: int, to_rev: int) -> RevisionCompareResponse:
    from_detail = get_revision_detail(wiki, from_rev)
    to_detail = get_revision_detail(wiki, to_rev)

    diff_lines = difflib.unified_diff(
        from_detail.text.splitlines(keepends=True),
        to_detail.text.splitlines(keepends=True),
        fromfile=f"{from_detail.title} (rev {from_rev})",
        tofile=f"{to_detail.title} (rev {to_rev})",
    )
    return RevisionCompareResponse(
        from_revid=from_rev,
        to_revid=to_rev,
        from_title=from_detail.title,
        to_title=to_detail.title,
        diff="".join(diff_lines),
    )
