# Research Agent

Research Agent 是一个工程化的个人研究员 Agent。当前版本为 **V0.1**，目标是输入研究问题后生成研究计划、搜索资料、读取来源、提取证据笔记、生成带引用的 Markdown 研究报告，并保存研究历史。

当前阶段只做个人研究员 Agent，暂不做 Agent 工作台、用户系统、复杂长期记忆或多 agent 协作。

## 当前功能

- 输入研究问题并选择研究深度：`quick` / `standard` / `deep`
- 生成结构化研究计划
- 通过 `SearchProvider` 抽象执行搜索，默认使用 mock provider
- 读取网页或 mock 来源内容，并记录失败原因
- 为每个成功读取的来源生成 source note
- 输出中文 Markdown 研究报告，参考来源只来自已读取来源
- 使用 SQLite 保存 research run 历史
- Next.js 前端展示首页、历史列表和详情页

## AI / 工程师入口

后续维护者或 AI Agent 可以按下面顺序快速进入项目：

- [AGENTS.md](./AGENTS.md)：AI 开工协议、必读顺序、边界和验证命令。
- [PROJECT_MAP.md](./PROJECT_MAP.md)：前端、后端、Agent、搜索、读取和数据库地图。
- [WORKFLOWS.md](./WORKFLOWS.md)：常见任务的修改路径和验证方式。
- [ROADMAP.md](./ROADMAP.md)：后续功能优先级和暂不做事项。
- [SKILL_ROUTING.md](./SKILL_ROUTING.md)：972 个 skill 的白名单使用规则。
- [TECHNICAL_REPORT.md](./TECHNICAL_REPORT.md)：完整架构、核心流程、模块边界和扩展路径。

## 技术栈

- Frontend: Next.js, TypeScript, App Router, Tailwind CSS
- Backend: Python, FastAPI, Pydantic, Uvicorn
- Database: SQLite + SQLAlchemy
- Agent: OpenAI API 封装，保留迁移到 OpenAI Agents SDK 的结构边界
- Search: `SearchProvider` 抽象，内置 mock provider 和 Tavily adapter

## 本地开发步骤

1. 复制环境变量：

```bash
cp .env.example .env
```

2. 后端安装依赖：

建议使用 Python 3.12 或 3.13。本项目本次验证使用 Python 3.12.13；如果你的默认 `python3` 是 Python 3.14 且依赖安装遇到解析或网络超时问题，请改用 Python 3.12/3.13 创建虚拟环境。

```bash
cd apps/api
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[test]"
```

3. 前端安装依赖：

```bash
cd apps/web
npm install
```

## 一键启动

macOS：

```bash
./scripts/start-mac.command
```

也可以在 Finder 里双击 `scripts/start-mac.command`。脚本会自动检查 `.env`、创建后端虚拟环境、安装依赖，并同时启动后端和前端。停止服务时，在启动窗口按 `Ctrl+C`。

Windows：

```bat
scripts\start-win.bat
```

也可以双击 `scripts\start-win.bat`。脚本会自动检查 `.env`、创建后端虚拟环境、安装依赖，并分别打开后端和前端 PowerShell 窗口。停止服务时，关闭这两个 PowerShell 窗口。

默认地址：

- 前端：`http://localhost:3000`
- 后端：`http://localhost:8000`
- 健康检查：`http://localhost:8000/health`

## 启动后端

```bash
cd apps/api
uvicorn app.main:app --reload --port 8000
```

健康检查：

```bash
curl http://localhost:8000/health
```

## 启动前端

```bash
cd apps/web
npm run dev
```

打开 http://localhost:3000。

## 运行测试

后端：

```bash
cd apps/api
pytest
```

前端：

```bash
cd apps/web
npm run typecheck
npm run lint
```

## 环境变量

所有密钥都通过环境变量配置，不要提交真实 `.env`。

- `OPENAI_API_KEY`: 可选。未配置时使用本地 fallback 逻辑。
- `OPENAI_MODEL`: OpenAI 模型名。
- `DATABASE_URL`: 默认 `sqlite:///./data/research_agent.db`。
- `SEARCH_PROVIDER`: 默认 `mock`。可设置为 `tavily`。
- `TAVILY_API_KEY`, `EXA_API_KEY`, `BRAVE_SEARCH_API_KEY`, `SERPAPI_API_KEY`: 搜索 provider 预留。
- `NEXT_PUBLIC_API_BASE_URL`: 前端访问后端的地址。

## 当前限制

- V0.1 同步执行 research run，后续可替换为异步任务队列。
- 默认 mock search，真实搜索目前实现 Tavily adapter，其它 provider 只预留环境变量位置。
- 没有登录系统、权限系统、付费系统。
- 没有 Agent 工作台、多 agent 协作、MCP 接入或 PDF 解析。
- 复杂字段第一版以 JSON text 保存，后续可以迁移 PostgreSQL 并拆表。

## 后续路线图

- 接入 OpenAI Agents SDK 的 tool boundary 和 trace。
- 增加真实搜索 provider：Exa、Brave Search、SerpAPI。
- 增加异步任务状态刷新与取消。
- 增加更严格的 claim -> evidence -> source 引用映射。
- 支持 PostgreSQL / Neon 部署。
- 部署到 Vercel + Render / Railway。
