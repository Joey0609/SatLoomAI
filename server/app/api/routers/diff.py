from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse

from app.api.deps import get_diff_service, get_wiki_manager
from app.core.logging import log_error, log_info, log_ok
from app.schemas.diff import (
    DiffSessionCreateRequest,
    DiffSessionCreateResponse,
    DiffSessionDetail,
    DiffSessionListResponse,
    DiffSubmitRequest,
    DiffSubmitResponse,
)
from app.services.diff import DiffService
from app.wiki.client import WikiClientManager

router = APIRouter(prefix="/v1/diff", tags=["diff"])
page_router = APIRouter(tags=["diff-ui"])

_TEMPLATE_DIR = Path(__file__).resolve().parents[2] / "templates"
_DIFF_VIEWER_HTML = _TEMPLATE_DIR / "diff_viewer.html"


@router.post("/sessions", response_model=DiffSessionCreateResponse, summary="创建差异审查会话")
def create_diff_session(
    req: DiffSessionCreateRequest,
    wiki: WikiClientManager = Depends(get_wiki_manager),
    diff_svc: DiffService = Depends(get_diff_service),
):
    log_info("DIFF", "创建差异审查会话", f"title=\"{req.title}\" open_browser={req.open_browser}")
    try:
        result = diff_svc.create_session(
            wiki,
            title=req.title,
            modified_text=req.modified_text,
            original_text=req.original_text,
            mode=req.mode,
            summary=req.summary,
            minor=req.minor,
            bot=req.bot,
            open_browser=req.open_browser,
        )
        log_ok(
            "DIFF",
            "创建差异审查会话完成",
            f"session_id={result.session_id} title=\"{result.title}\" +{result.stats.added_lines}/-{result.stats.removed_lines}",
        )
        return result
    except Exception as exc:
        log_error("DIFF", "创建差异审查会话失败", f"title=\"{req.title}\" error={exc}")
        raise


@router.get("/sessions", response_model=DiffSessionListResponse, summary="列出差异审查会话")
def list_diff_sessions(diff_svc: DiffService = Depends(get_diff_service)):
    return diff_svc.list_sessions()


@router.get("/sessions/{session_id}", response_model=DiffSessionDetail, summary="获取差异审查会话详情")
def get_diff_session(session_id: str, diff_svc: DiffService = Depends(get_diff_service)):
    return diff_svc.get_session(session_id)


@router.post("/sessions/{session_id}/submit", response_model=DiffSubmitResponse, summary="确认并一键提交到 Wiki")
def submit_diff_session(
    session_id: str,
    req: DiffSubmitRequest,
    wiki: WikiClientManager = Depends(get_wiki_manager),
    diff_svc: DiffService = Depends(get_diff_service),
):
    log_info("DIFF", "提交差异审查会话", f"session_id={session_id} summary=\"{req.summary}\"")
    try:
        result = diff_svc.submit_session(wiki, session_id, req)
        log_ok("DIFF", "提交差异审查会话成功", f"session_id={session_id} title=\"{result.title}\" mode={result.mode}")
        return result
    except Exception as exc:
        log_error("DIFF", "提交差异审查会话失败", f"session_id={session_id} error={exc}")
        raise


@page_router.get("/diff", response_class=HTMLResponse, include_in_schema=False)
@page_router.get("/diff/{session_id}", response_class=HTMLResponse, include_in_schema=False)
def diff_viewer_page(session_id: str | None = None):
    html = _DIFF_VIEWER_HTML.read_text(encoding="utf-8")
    return HTMLResponse(content=html)
