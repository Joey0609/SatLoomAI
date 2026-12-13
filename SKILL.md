---
name: satloom-wiki-editor
description: 使用本仓库的本地 MediaWiki API / MCP 工具、快照和差异工具，读取、起草、审查或编辑 sat.huijiwiki.com 词条。适用于卫星百科词条的新建、更新和校对任务。
metadata:
  short-description: SatLoomAI 本地 API / MCP 操作指南与编辑流程
---

# SatLoomAI MCP 与编辑操作指南

本指南定义通过本地 MediaWiki API / MCP 工具操作 `sat.huijiwiki.com` 的标准流程与接口。词条正文风格、常用一级标题、格式与分类要求见 [WIKI_STYLE_GUIDE.md](WIKI_STYLE_GUIDE.md)；本地服务安装与启动见 [server/README.md](server/README.md)。

---

## 1. 编辑工作流

1. **检查服务**：确认 `GET http://127.0.0.1:6280/health` 返回 `{"ok": true}`；未启动时在 `server/` 下执行 `.venv\Scripts\python.exe run.py`。
2. **读取原文与建档**：调用 `GET /v1/pages/{title}`（或 MCP 工具 `page.get`）读取现有词条；新建词条前确认 `exists` 为 `false`。将原文保存为 `cache/{词条名}_{YYYYMMDDHHmmss}_original.wikitext`（含命名空间时用全角冒号）。
3. **起草与内链校验**：依据 [WIKI_STYLE_GUIDE.md](WIKI_STYLE_GUIDE.md) 起草完整 Wikitext。完成后可调用 `POST /v1/check-pagename` 或 MCP 工具 `pagelist.check` 检索正文中命中的站内已有词条。返回列表仅供参考，不会自动补全 `[[...]]`：未匹配到的词条不要加 `[[]]`，已匹配到的词条需结合上下文语义判断是否加超链接。
4. **保存修改稿并创建内置 Diff 审查会话**：将修改稿保存为 `cache/{词条名}_{YYYYMMDDHHmmss}_modified.wikitext`，并调用 `POST /v1/diff/sessions`（或 MCP 工具 `diff.create`，传入 `title`、`modified_text`、`original_text`、`summary`、`open_browser: true`）在浏览器打开 `http://127.0.0.1:6280/diff/{session_id}`。用户可在页面内实时编辑修改稿并查看实时差异对比，也可直接点击「确认并提交」一键写入 Wiki。
5. **展示摘要并等待确认**：向用户展示词条名、操作类型、变更要点、来源、字数变化与 Diff 页面地址。**未获用户明确确认（或用户自行在 Diff 页点击提交）前，禁止写入、删除或上传。**
6. **推送并核实**：用户确认由 AI 推送时，调用 `POST /v1/pages`（新建）或 `PUT /v1/pages/{title}`（修改），在 `summary` 中注明来源与变更内容。若响应不明确或失败，先重新 `GET /v1/pages/{title}` 核实页面状态再决定是否重试。

---

## 2. 本地 API 与 MCP 工具速查

- **Base URL**：`http://127.0.0.1:6280`（交互文档 `/docs`，健康检查 `/health`）
- **安全边界**：不要读取、打印或提交 `server/credentials.json` 或快照中的敏感信息；`cache/` 已被 Git 忽略。

### REST 端点

| 类别 | 方法与路径 | 说明 |
|---|---|---|
| 页面 | `GET /v1/pages/{title}` | 读取页面内容（返回 `title`、`text`、`exists`） |
| 页面 | `POST /v1/pages` | 新建页面（`title`、`text`、`summary`、`minor`、`bot`） |
| 页面 | `PUT /v1/pages/{title}` | 修改页面（`text`、`summary`、`minor`、`bot`） |
| 页面 | `DELETE /v1/pages/{title}` | 删除页面（`reason`，须用户明确要求） |
| 修订 | `GET /v1/pages/{title}/revisions` | 查询修订历史（`limit`、`continue`、`dir`、`include_content`） |
| 修订 | `GET /v1/revisions/{revid}` | 获取指定修订版本内容与元数据 |
| 修订 | `GET /v1/revisions/compare` | 对比两个修订版本（`from_rev`、`to_rev`） |
| 分类 | `GET /v1/categories` | 分页列出分类（`limit`、`continue`） |
| 分类 | `GET /v1/categories/{name}/members` | 列出分类成员（`limit`、`continue`） |
| 文件 | `GET /v1/files/{filename}/info` / `usage` / `download` | 查询文件元数据、引用页面或下载 |
| 文件 | `POST /v1/files/upload` | 上传文件（`multipart`，须用户明确确认） |
| 站点 | `GET /v1/site/info` | 获取站点信息、命名空间与统计 |
| 站点 | `GET /v1/site/recentchanges` | 最近更改（`limit`、`continue`、`namespace`） |
| 词条检索 | `GET /v1/pagelist` | 获取缓存的全站词条标题列表 |
| 词条检索 | `POST /v1/check-pagename` | 基于 Aho-Corasick 检测文本中命中的已有词条名 |
| 差异审查 | `POST /v1/diff/sessions` | 创建交互式差异审查会话并可选自动打开浏览器 |
| 差异审查 | `GET /v1/diff/sessions` / `{session_id}` | 列出或获取差异审查会话详情 |
| 差异审查 | `POST /v1/diff/sessions/{session_id}/submit` | 一键确认并提交当前修改稿到 Wiki |
| 差异页面 | `GET /diff` / `GET /diff/{session_id}` | 打开交互式实时编辑对比与一键提交 Web 页面 |
| 管理 | `POST /v1/admin/shutdown` | 关闭本地服务 |

### 统一工具入口（MCP 风格）

- `GET /v1/tools`：列出可用工具及参数 Schema
- `POST /v1/tools/call`：请求体 `{"name": "<tool_name>", "args": {...}}`
- 可用工具：`page.get`、`page.create`、`page.update`、`page.delete`、`page.revisions`、`page.revision_get`、`page.revision_compare`、`category.list`、`category.members`、`file.info`、`file.usage`、`site.recentchanges`、`pagelist.check`、`diff.create`、`diff.list`
