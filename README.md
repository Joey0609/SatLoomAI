# SatLoomAI

**AI 辅助的卫星百科（sat.huijiwiki.com）词条编辑工具链和 MCP 服务器。**

SatLoomAI 将 AI Harness 代理与本地 MediaWiki API 服务结合在一起，实现自动化、可审查的 Wiki 词条编辑工作流。

本仓库根目录同时符合 Agent Skill 格式，可作为 `satloom-wiki-editor` 技能仓库安装。入口说明见 [SKILL.md](SKILL.md)。

### 安装为 Codex Skill

将本仓库克隆或复制到 Codex skills 目录，并使用技能名作为目录名：

```powershell
git clone <仓库地址> "$env:USERPROFILE\.codex\skills\satloom-wiki-editor"
```

如果使用自定义 `CODEX_HOME`，目标目录改为 `$env:CODEX_HOME\skills\satloom-wiki-editor`。安装后可在对话中调用 `$satloom-wiki-editor`；技能的界面信息位于 `agents/openai.yaml`。

---

## 项目结构

```
├── server/                  # 本地 Wiki API / MCP 服务（FastAPI，内置差异审查页面）
│   ├── app/                 #   分层应用（core → wiki → services → api → schemas → templates）
│   ├── run.py               #   服务启动入口
│   ├── config.json          #   站点与端口配置
│   ├── credentials.json     #   登录凭证（已 gitignore）
│   └── requirements.txt     #   依赖
├── cache/                   # 编辑前/后的 Wikitext 快照缓存
├── SKILL.md                 # AI 编辑工作流与本地 API / MCP 操作指南
├── WIKI_STYLE_GUIDE.md      # 卫星百科编写规范与编辑风格
└── README.md                # 本文件
```

---

## 功能

| 功能块 | 说明 |
|---|---|
| **Wiki API 代理** | 通过本地 HTTP 服务（:6280）封装 MediaWiki API，提供页面 CRUD、分类查询、文件上传等 REST 接口 |
| **Cloudflare 绕过** | 内置 cloudscraper，自动处理 Cloudflare JS Challenge |
| **AI 编排工作流** | 定义了一套标准流程：数据获取 → 内容生成 → 差异对比 → 用户确认 → 推送编辑 |
| **编辑规则引擎** | 统一整理为 `WIKI_STYLE_GUIDE.md`，AI 据此生成合规内容 |
| **内置差异审查** | 服务内置 `/diff/{session_id}` 交互式页面，支持实时编辑、实时对比与一键确认提交 |
| **缓存快照** | 每次编辑自动保存 original / modified 双份快照到 cache/，支持审计回溯 |

---

## 使用方法

这套工具链设计为在 AI Harness 中运行。基本流程如下：

### 0. 配置你的credentials.json

在 `server/credentials.json` 中配置你的卫星百科账号和密码：

```json
{
  "username": "你的用户名",
  "password": "你的密码"
}
```
你也可以选择向管理索要机器人SatLoomAI的账号及其密码。

### 1. 启动本地 API 服务

在 `server/` 目录下激活虚拟环境并启动：

```powershell
# 首次：创建虚拟环境并安装依赖
cd server
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 启动服务
.venv\Scripts\python.exe run.py
```

服务启动后，访问 `http://127.0.0.1:6280/health` 验证，查看 API 文档请访问 `http://127.0.0.1:6280/docs`。

### 2. 在 AI Harness 中发起编辑任务

在 AI Harness 对话中向 AI（Brother Whale）提出编辑请求，例如：

> "帮我把卫星百科中「凝视号」的词条更新一下，数据来源是 https://example.com/ning-shi-hao"（其实也可以把该文件作为一个SKILL）。

### 3. AI 自动执行编辑流程

AI 会按照 `SKILL.md` 的操作流程与 `WIKI_STYLE_GUIDE.md` 的站点风格执行：

1. **前置检查** — 检查本地服务是否运行，必要时自动启动
2. **拉取原词条** — `GET /v1/pages/{title}` 获取现有 Wiki 内容
3. **缓存原版** — 保存到 `cache/{词条名}_{时间戳}_original.wikitext`
4. **生成修改版** — 结合参考资料与站点风格生成新内容，并用 `POST /v1/check-pagename` 校对内链
5. **差异对比** — 调用 `POST /v1/diff/sessions`（或 `diff.create`）打开内置实时对比与编辑页面
6. **展示变更 + 等待确认** — 向用户展示增删改摘要与审查链接
7. **推送编辑** — 用户可在 Diff 页面直接编辑并一键点击「确认并提交」，或确认后由 AI 调用 `PUT /v1/pages/{title}` 写入 Wiki

### 4. 审查并确认

AI 会向您展示变更摘要并自动打开 `http://127.0.0.1:6280/diff/{session_id}`，您可以在页面内直接微调修改稿、实时查看差异变化，并点击「确认并提交」一键推送到 Wiki。

---

## API 概览

| 端点 | 说明 |
|---|---|
| `GET /health` | 健康检查 |
| `GET /v1/pages/{title}` | 获取词条内容 |
| `POST /v1/pages` | 创建新词条 |
| `PUT /v1/pages/{title}` | 修改词条 |
| `DELETE /v1/pages/{title}` | 删除词条 |
| `GET /v1/categories` | 列出分类 |
| `GET /v1/categories/{name}/members` | 分类成员列表 |
| `GET /v1/files/{filename}/info` | 文件信息 |
| `POST /v1/files/upload` | 上传文件 |
| `POST /v1/diff/sessions` | 创建内置差异审查会话 |
| `GET /diff/{session_id}` | 交互式实时编辑对比与一键提交页面 |
| `POST /v1/admin/shutdown` | 关闭服务 |

详细文档见 `server/README.md`。
