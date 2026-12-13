from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.api.deps import get_diff_service, get_pagelist_service, get_wiki_manager
from app.core.logging import log_info, log_error, log_ok
from app.schemas.common import OkResponse
from app.schemas.diff import DiffSessionCreateRequest
from app.schemas.pagelist import CheckPagenameRequest, CheckPagenameResponse
from app.schemas.pages import PageCreateRequest, PageDeleteRequest, PageUpdateRequest
from app.services.categories import list_categories, list_category_members
from app.services.diff import DiffService
from app.services.files import get_file_info, get_file_usage
from app.services.pagelist import PageListService
from app.services.pages import (
    compare_revisions,
    create_page,
    delete_page,
    get_page_content,
    get_page_revisions,
    get_revision_detail,
    update_page,
)
from app.services.site import list_recent_changes
from app.wiki.client import WikiClientManager

router = APIRouter(prefix="/v1/tools", tags=["tools"])


# 轻量 MCP 风格：提供 tool 列表与统一调用入口（不替代 REST 路由，只是聚合层）
TOOLS: dict[str, dict[str, Any]] = {
    "page.get": {"description": "获取词条内容", "args": {"title": "str"}},
    "page.create": {"description": "创建词条", "args_schema": PageCreateRequest.model_json_schema()},
    "page.update": {
        "description": "修改词条",
        "args": {"title": "str"},
        "args_schema": PageUpdateRequest.model_json_schema(),
    },
    "page.delete": {
        "description": "删除词条",
        "args": {"title": "str"},
        "args_schema": PageDeleteRequest.model_json_schema(),
    },
    "category.list": {"description": "列出分类", "args": {"limit": "int", "continue": "str?"}},
    "category.members": {"description": "列出分类成员", "args": {"name": "str", "limit": "int", "continue": "str?"}},
    "file.info": {"description": "获取文件信息", "args": {"filename": "str"}},
    "file.usage": {"description": "获取文件使用情况", "args": {"filename": "str", "limit": "int", "continue": "str?"}},
    "page.revisions": {
        "description": "获取词条修订历史列表",
        "args": {
            "title": "str",
            "limit": "int (default 20)",
            "continue": "str?",
            "dir": "older|newer (default older)",
            "include_content": "bool (default false)",
        },
    },
    "page.revision_get": {
        "description": "获取指定修订版本的内容与元数据",
        "args": {"revid": "int"},
    },
    "page.revision_compare": {
        "description": "对比两个修订版本的差异",
        "args": {"from_rev": "int", "to_rev": "int"},
    },
    "site.recentchanges": {
        "description": "获取站点最近更改记录",
        "args": {"limit": "int (default 50)", "continue": "str?", "namespace": "int?"},
    },
    "pagelist.check": {
        "description": (
            "检测文本中命中的站内已有词条名称，返回匹配到的页面列表以便决定需要添加的 [[超链接]]。"
            "注意：匹配结果仅供参考，不会自动补全；未匹配到的词条不要加 [[]]；"
            "已匹配到的词条需结合上下文语义判断是否加链接。"
        ),
        "args": {"text": "str"},
        "args_schema": CheckPagenameRequest.model_json_schema(),
    },
    "diff.create": {
        "description": "创建 Wikitext 交互式差异审查会话并在浏览器打开实时对比与一键提交页面",
        "args_schema": DiffSessionCreateRequest.model_json_schema(),
    },
    "diff.list": {
        "description": "列出当前待审与已提交的差异审查会话",
        "args": {},
    },
}


@router.get("", summary="列出所有工具")
def list_tools():
    log_info("TOOL", "列出所有工具")
    items = [{"name": k, **v} for k, v in TOOLS.items()]
    log_ok("TOOL", f"列出工具完成", f"count={len(items)}")
    return {"items": items}


@router.post("/call", summary="统一工具调用")
def call_tool(
    payload: dict,
    wiki: WikiClientManager = Depends(get_wiki_manager),
    pagelist_svc: PageListService = Depends(get_pagelist_service),
    diff_svc: DiffService = Depends(get_diff_service),
):
    name = payload.get("name")
    args = payload.get("args") or {}

    if name not in TOOLS:
        raise RuntimeError(f"未知工具: {name}")

    log_info("TOOL", f"调用工具", f"name=\"{name}\" args={args}")

    try:
        if name == "page.get":
            result = get_page_content(wiki, title=str(args.get("title", ""))).model_dump()
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\"")
            return result

        if name == "page.create":
            req = PageCreateRequest(**args)
            create_page(wiki, title=req.title, text=req.text, summary=req.summary, minor=req.minor, bot=req.bot)
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" title=\"{req.title}\"")
            return OkResponse().model_dump()

        if name == "page.update":
            title = str(args.get("title", ""))
            req = PageUpdateRequest(**{k: v for k, v in args.items() if k != "title"})
            update_page(wiki, title=title, text=req.text, summary=req.summary, minor=req.minor, bot=req.bot)
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" title=\"{title}\"")
            return OkResponse().model_dump()

        if name == "page.delete":
            title = str(args.get("title", ""))
            req = PageDeleteRequest(**{k: v for k, v in args.items() if k != "title"})
            delete_page(wiki, title=title, reason=req.reason)
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" title=\"{title}\"")
            return OkResponse().model_dump()

        if name == "category.list":
            limit = int(args.get("limit", 50))
            cont = args.get("continue")
            result = list_categories(wiki, limit=limit, continue_token=str(cont) if cont else None).model_dump()
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" limit={limit}")
            return result

        if name == "category.members":
            cat = str(args.get("name", ""))
            limit = int(args.get("limit", 50))
            cont = args.get("continue")
            result = list_category_members(wiki, category_name=cat, limit=limit, continue_token=str(cont) if cont else None).model_dump()
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" category=\"{cat}\" limit={limit}")
            return result

        if name == "file.info":
            result = get_file_info(wiki, filename=str(args.get("filename", ""))).model_dump()
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\"")
            return result

        if name == "file.usage":
            filename = str(args.get("filename", ""))
            limit = int(args.get("limit", 50))
            cont = args.get("continue")
            result = get_file_usage(wiki, filename=filename, limit=limit, continue_token=str(cont) if cont else None).model_dump()
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" filename=\"{filename}\" limit={limit}")
            return result

        if name == "page.revisions":
            title = str(args.get("title", ""))
            limit = int(args.get("limit", 20))
            cont = args.get("continue")
            direction = str(args.get("dir", "older"))
            include_content = bool(args.get("include_content", False))
            result = get_page_revisions(
                wiki,
                title=title,
                limit=limit,
                continue_token=str(cont) if cont else None,
                direction=direction,
                include_content=include_content,
            ).model_dump()
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" title=\"{title}\" count={len(result.get('items', []))}")
            return result

        if name == "page.revision_get":
            revid = int(args["revid"])
            result = get_revision_detail(wiki, revid=revid).model_dump()
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" revid={revid}")
            return result

        if name == "page.revision_compare":
            from_rev = int(args["from_rev"])
            to_rev = int(args["to_rev"])
            result = compare_revisions(wiki, from_rev=from_rev, to_rev=to_rev).model_dump()
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" from_rev={from_rev} to_rev={to_rev}")
            return result

        if name == "site.recentchanges":
            limit = int(args.get("limit", 50))
            cont = args.get("continue")
            ns = int(args["namespace"]) if args.get("namespace") is not None else None
            result = list_recent_changes(
                wiki,
                limit=limit,
                continue_token=str(cont) if cont else None,
                namespace=ns,
            ).model_dump()
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" count={len(result.get('items', []))}")
            return result

        if name == "pagelist.check":
            req = CheckPagenameRequest(**args)
            matched = pagelist_svc.check_pagename(req.text)
            result = CheckPagenameResponse(total=len(matched), matched_titles=matched).model_dump()
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" total={result['total']}")
            return result

        if name == "diff.create":
            req = DiffSessionCreateRequest(**args)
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
            ).model_dump()
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" session_id={result['session_id']}")
            return result

        if name == "diff.list":
            result = diff_svc.list_sessions().model_dump()
            log_ok("TOOL", f"工具执行成功", f"name=\"{name}\" count={len(result.get('items', []))}")
            return result

        raise RuntimeError(f"未实现工具: {name}")

    except Exception as exc:
        log_error("TOOL", f"工具执行失败", f"name=\"{name}\" error={exc}")
        raise
