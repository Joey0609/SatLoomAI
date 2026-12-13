from __future__ import annotations

from pathlib import Path

from fastapi import Request

from app.core.config import AppConfig, Credentials, load_app_config, load_credentials
from app.services.diff import DiffService
from app.services.pagelist import PageListService
from app.wiki.client import WikiClientManager, WikiRequestContext


def get_server_dir() -> Path:
    # server/app/api/deps.py -> server/
    return Path(__file__).resolve().parents[2]


def get_config(request: Request) -> AppConfig:
    cfg: AppConfig | None = getattr(request.app.state, "config", None)
    if cfg is not None:
        return cfg

    server_dir = get_server_dir()
    cfg = load_app_config(server_dir)
    request.app.state.config = cfg
    return cfg


def get_credentials(request: Request) -> Credentials:
    creds: Credentials | None = getattr(request.app.state, "creds", None)
    if creds is not None:
        return creds

    server_dir = get_server_dir()
    creds = load_credentials(server_dir)
    request.app.state.creds = creds
    return creds


def get_wiki_manager(request: Request) -> WikiClientManager:
    mgr: WikiClientManager | None = getattr(request.app.state, "wiki", None)
    if mgr is not None:
        return mgr

    cfg = get_config(request)
    creds = get_credentials(request)

    mgr = WikiClientManager(cfg.site, creds, WikiRequestContext())
    request.app.state.wiki = mgr
    return mgr


def get_pagelist_service(request: Request) -> PageListService:
    svc: PageListService | None = getattr(request.app.state, "pagelist_service", None)
    if svc is not None:
        return svc

    # 如果服务尚未初始化（非启动后首次调用），使用 wiki 构建
    wiki = get_wiki_manager(request)
    from app.services.pagelist import PageListService as _PLS

    svc = _PLS(wiki)
    request.app.state.pagelist_service = svc
    return svc


def get_diff_service(request: Request) -> DiffService:
    svc: DiffService | None = getattr(request.app.state, "diff_service", None)
    if svc is not None:
        return svc

    cfg = get_config(request)
    base_http_url = f"http://{cfg.server.host}:{cfg.server.port}"
    svc = DiffService(base_http_url=base_http_url, wiki_base_url=cfg.site.base_url)
    request.app.state.diff_service = svc
    return svc
