# Research Agent 项目地图

这份地图用于快速建立心智模型。更完整的架构说明见 `TECHNICAL_REPORT.md`。

## 一句话模型

Research Agent 是一个同步 research pipeline：

```text
Question + Depth
  -> ResearchPlan
  -> SearchResult[]
  -> SourceDocument[]
  -> SourceNote[]
  -> Markdown Report
  -> ResearchRun persisted in SQLite
```

前端负责输入、导航和展示；后端负责研究流程、LLM、搜索、网页读取和持久化。

## 运行时数据流

```text
User
  -> Next.js page / components
  -> apps/web/lib/api.ts
  -> FastAPI router
  -> ResearchService
  -> ResearcherAgent / SearchProvider / WebReader
  -> RunLogger
  -> SQLite
  -> run detail page
```

关键接口：

- `GET /health`
- `POST /research/runs`
- `GET /research/runs`
- `GET /research/runs/{run_id}`

## 后端地图

后端位于 `apps/api`。

- `app/main.py`：FastAPI app、CORS、lifespan 初始化。
- `app/config.py`：环境变量和 settings。
- `app/database.py`：SQLAlchemy engine、session、Base。
- `app/routers/research.py`：research run API 入口。
- `app/services/research_service.py`：核心 pipeline 编排。
- `app/services/run_logger.py`：`ResearchRun` 持久化和反序列化。
- `app/agents/prompts.py`：planner、source note、report writer prompts。
- `app/agents/researcher.py`：OpenAI 调用、fallback 逻辑、报告 URL 清理。
- `app/tools/search/base.py`：`SearchProvider` 抽象。
- `app/tools/search/mock_search.py`：默认 mock provider。
- `app/tools/search/tavily_search.py`：Tavily adapter。
- `app/tools/search/factory.py`：搜索 provider 选择。
- `app/tools/reader/web_reader.py`：`mock://` 和 `http(s)://` 来源读取。
- `app/schemas/research.py`：API 和 pipeline 的 Pydantic schema。
- `app/models/research_run.py`：SQLite ORM 模型。
- `app/tests/`：后端测试。

## 前端地图

前端位于 `apps/web`。

- `app/layout.tsx`：全局布局和导航。
- `app/page.tsx`：首页，提交研究问题。
- `app/runs/page.tsx`：历史 research run 列表。
- `app/runs/[id]/page.tsx`：单次 run 详情。
- `components/ResearchForm.tsx`：问题和深度表单。
- `components/PlanViewer.tsx`：研究计划展示。
- `components/SourceList.tsx`：搜索结果、来源和笔记展示。
- `components/ReportViewer.tsx`：Markdown 报告渲染。
- `components/RunStatus.tsx`：状态标签。
- `lib/api.ts`：前端 API client。
- `lib/types.ts`：前端类型定义。

## 主要边界

- `ResearchService` 是 research run 主编排器，不要把流程状态散落到 router。
- `ResearcherAgent` 是 LLM 边界；OpenAI SDK、fallback 计划、笔记和报告逻辑都在这里收口。
- `SearchProvider` 是搜索工具边界；新增搜索服务时保持 `SearchResult` 输出一致。
- `WebReader` 是网页读取工具边界；读取失败应记录错误，不应直接中断整个 run。
- `RunLogger` 是持久化边界；复杂字段当前以 JSON text 存在 SQLite。
- 前端只消费后端 API，不读取服务端密钥。

## 配置和状态

环境变量模板在 `.env.example`。

- `OPENAI_API_KEY`：可选；未配置时走 fallback。
- `OPENAI_MODEL`：OpenAI 模型名。
- `DATABASE_URL`：默认 `sqlite:///./data/research_agent.db`。
- `SEARCH_PROVIDER`：默认 `mock`，可设为 `tavily`。
- `TAVILY_API_KEY`、`EXA_API_KEY`、`BRAVE_SEARCH_API_KEY`、`SERPAPI_API_KEY`：搜索 provider 预留。
- `NEXT_PUBLIC_API_BASE_URL`：前端访问后端的地址。

深度参数当前在 `apps/api/app/services/research_service.py` 的 `DEPTH_LIMITS` 中维护。
