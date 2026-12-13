from __future__ import annotations

import difflib
import threading
import uuid
import webbrowser
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal
from urllib.parse import quote

from app.core.errors import AppError
from app.schemas.diff import (
    DiffSessionCreateResponse,
    DiffSessionDetail,
    DiffSessionListResponse,
    DiffSessionSummaryItem,
    DiffStats,
    DiffSubmitRequest,
    DiffSubmitResponse,
)
from app.services.pages import create_page, get_page_content, update_page
from app.wiki.client import WikiClientManager


def compute_diff_stats(original_text: str, modified_text: str) -> DiffStats:
    orig_lines = original_text.splitlines()
    mod_lines = modified_text.splitlines()
    matcher = difflib.SequenceMatcher(None, orig_lines, mod_lines, autojunk=False)

    added = 0
    removed = 0
    blocks = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        blocks += 1
        if tag in ("insert", "replace"):
            added += j2 - j1
        if tag in ("delete", "replace"):
            removed += i2 - i1

    return DiffStats(
        added_lines=added,
        removed_lines=removed,
        changed_blocks=blocks,
        original_lines=len(orig_lines),
        modified_lines=len(mod_lines),
        original_chars=len(original_text),
        modified_chars=len(modified_text),
    )


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


@dataclass
class DiffSessionRecord:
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


class DiffService:
    """管理集成在本地服务中的 Wikitext 交互式差异审查会话。"""

    def __init__(self, *, base_http_url: str, wiki_base_url: str, max_sessions: int = 100):
        self._base_http_url = base_http_url.rstrip("/")
        self._wiki_base_url = wiki_base_url.rstrip("/")
        self._max_sessions = max_sessions
        self._lock = threading.RLock()
        self._sessions: OrderedDict[str, DiffSessionRecord] = OrderedDict()

    def _session_url(self, session_id: str) -> str:
        return f"{self._base_http_url}/diff/{session_id}"

    def _wiki_page_url(self, title: str) -> str:
        encoded = quote(title.replace(" ", "_"), safe="/:")
        return f"{self._wiki_base_url}/wiki/{encoded}"

    def create_session(
        self,
        wiki: WikiClientManager,
        *,
        title: str,
        modified_text: str,
        original_text: str | None = None,
        mode: Literal["update", "create"] | None = None,
        summary: str = "",
        minor: bool = False,
        bot: bool = False,
        open_browser: bool = True,
    ) -> DiffSessionCreateResponse:
        clean_title = title.strip()
        if not clean_title:
            raise AppError(code="invalid_title", message="词条标题不能为空", status_code=400)

        resolved_original = original_text
        resolved_mode: Literal["update", "create"]
        if resolved_original is None:
            page = get_page_content(wiki, clean_title)
            resolved_original = page.text if page.exists else ""
            resolved_mode = mode or ("update" if page.exists else "create")
        else:
            resolved_mode = mode or ("create" if resolved_original == "" else "update")

        session_id = uuid.uuid4().hex[:12]
        record = DiffSessionRecord(
            session_id=session_id,
            title=clean_title,
            mode=resolved_mode,
            original_text=resolved_original,
            modified_text=modified_text,
            summary=summary,
            minor=minor,
            bot=bot,
            status="pending",
            created_at=_utc_now_iso(),
        )

        with self._lock:
            self._sessions[session_id] = record
            self._sessions.move_to_end(session_id)
            while len(self._sessions) > self._max_sessions:
                self._sessions.popitem(last=False)

        url = self._session_url(session_id)
        if open_browser:
            try:
                webbrowser.open_new_tab(url)
            except Exception:
                # 无图形界面环境不阻断 API 返回
                pass

        return DiffSessionCreateResponse(
            session_id=session_id,
            url=url,
            title=record.title,
            mode=record.mode,
            stats=compute_diff_stats(record.original_text, record.modified_text),
        )

    def _get_record(self, session_id: str) -> DiffSessionRecord:
        with self._lock:
            record = self._sessions.get(session_id)
            if record is None:
                raise AppError(
                    code="diff_session_not_found",
                    message=f"差异审查会话不存在或已过期: {session_id}",
                    status_code=404,
                )
            return record

    def get_session(self, session_id: str) -> DiffSessionDetail:
        with self._lock:
            record = self._get_record(session_id)
            return DiffSessionDetail(
                session_id=record.session_id,
                title=record.title,
                mode=record.mode,
                original_text=record.original_text,
                modified_text=record.modified_text,
                summary=record.summary,
                minor=record.minor,
                bot=record.bot,
                status=record.status,
                created_at=record.created_at,
                submitted_at=record.submitted_at,
                wiki_url=self._wiki_page_url(record.title),
                stats=compute_diff_stats(record.original_text, record.modified_text),
            )

    def list_sessions(self) -> DiffSessionListResponse:
        with self._lock:
            items = [
                DiffSessionSummaryItem(
                    session_id=rec.session_id,
                    url=self._session_url(rec.session_id),
                    title=rec.title,
                    mode=rec.mode,
                    status=rec.status,
                    summary=rec.summary,
                    created_at=rec.created_at,
                    submitted_at=rec.submitted_at,
                    stats=compute_diff_stats(rec.original_text, rec.modified_text),
                )
                for rec in reversed(self._sessions.values())
            ]
        return DiffSessionListResponse(items=items)

    def submit_session(
        self,
        wiki: WikiClientManager,
        session_id: str,
        req: DiffSubmitRequest,
    ) -> DiffSubmitResponse:
        with self._lock:
            record = self._get_record(session_id)
            title = record.title
            target_mode = req.mode or record.mode

        if target_mode == "create":
            create_page(
                wiki,
                title=title,
                text=req.modified_text,
                summary=req.summary,
                minor=req.minor,
                bot=req.bot,
            )
        else:
            update_page(
                wiki,
                title=title,
                text=req.modified_text,
                summary=req.summary,
                minor=req.minor,
                bot=req.bot,
            )

        submitted_at = _utc_now_iso()
        with self._lock:
            record = self._get_record(session_id)
            record.modified_text = req.modified_text
            record.summary = req.summary
            record.minor = req.minor
            record.bot = req.bot
            record.mode = target_mode
            record.status = "submitted"
            record.submitted_at = submitted_at

        return DiffSubmitResponse(
            ok=True,
            session_id=session_id,
            title=title,
            mode=target_mode,
            submitted_at=submitted_at,
            wiki_url=self._wiki_page_url(title),
        )
