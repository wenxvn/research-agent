# Research Agent V0.1 技术报告

本文面向后续接手项目的 AI 或工程师，用于在不通读全部代码的情况下快速理解 Research Agent 的整体架构、核心流程、模块边界和扩展方向。

## 1. 项目定位

Research Agent 是一个个人研究员 Agent。用户输入研究问题并选择研究深度后，系统会同步执行一次 research run：生成研究计划、搜索资料、读取来源、提取来源笔记、合成中文 Markdown 报告，并把完整过程保存到本地 SQLite。

当前版本是 V0.1，刻意保持个人工具范围：

- 不做 Agent 工作台。
- 不做多 Agent 系统。
- 不做登录、权限、付费系统。
- 不做复杂长期记忆。
- 不接入 MCP、PDF 解析或浏览器自动化。

## 2. 技术栈总览

前端位于 `apps/web`：

- Next.js App Router
- TypeScript
- Tailwind CSS
- React Markdown

后端位于 `apps/api`：

- FastAPI
- Pydantic
- SQLAlchemy
- SQLite
- OpenAI Python SDK
- httpx + BeautifulSoup

Agent 层当前使用 OpenAI API 封装，并在未配置 `OPENAI_API_KEY` 时走 deterministic fallback。结构上保留了未来迁移到 OpenAI Agents SDK 的边界。

## 3. 高层架构

```mermaid
flowchart LR
  U["User"] --> W["Next.js Web App"]
  W --> A["FastAPI API"]
  A --> S["ResearchService Pipeline"]
  S --> AG["ResearcherAgent"]
  S --> SP["SearchProvider"]
  S --> WR["WebReader"]
  S --> DB["SQLite via SQLAlchemy"]
  AG --> OAI["OpenAI API optional"]
  SP --> MOCK["Mock Search"]
  SP --> TAV["Tavily optional"]
```

关键边界：

- 前端只调用后端 API，不接触任何 LLM 或搜索 API key。
- 后端 `ResearchService` 是 research run 的主编排器。
- `ResearcherAgent` 是 LLM 边界。
- `SearchProvider` 是搜索工具边界。
- `WebReader` 是网页读取工具边界。
- `RunLogger` 是持久化读写边界。

## 4. 目录导览

```text
apps/api/
  app/main.py                       FastAPI app factory, CORS, lifespan init
  app/config.py                     环境变量与 Settings
  app/database.py                   SQLAlchemy engine/session/Base
  app/models/research_run.py        ResearchRun ORM 模型
  app/schemas/research.py           API 与 pipeline 的 Pydantic schema
  app/routers/health.py             GET /health
  app/routers/research.py           research run API
  app/agents/prompts.py             planner/note/report prompts
  app/agents/researcher.py          LLM/fallback planner, note, report writer
  app/services/research_service.py  核心 research pipeline
  app/services/run_logger.py        ResearchRun 持久化与反序列化
  app/tools/search/base.py          SearchProvider 抽象
  app/tools/search/mock_search.py   默认 mock search provider
  app/tools/search/tavily_search.py Tavily adapter
  app/tools/search/factory.py       provider 选择逻辑
  app/tools/reader/web_reader.py    mock/web URL 读取与正文提取
  app/utils/                        id/time/markdown helpers
  app/tests/                        后端基础测试

apps/web/
  app/layout.tsx                    全局布局与导航
  app/page.tsx                      首页：提交研究问题
  app/runs/page.tsx                 历史任务列表
  app/runs/[id]/page.tsx            单次任务详情页
  components/ResearchForm.tsx       创建 research run 的表单
  components/PlanViewer.tsx         研究计划展示
  components/SourceList.tsx         搜索结果、来源、笔记展示
  components/ReportViewer.tsx       Markdown 报告渲染
  components/RunStatus.tsx          状态标签
  lib/api.ts                        前端 API client
  lib/types.ts                      前端类型定义
```

## 5. 核心后端流程

入口是 `POST /research/runs`，定义在 `apps/api/app/routers/research.py`。路由创建 `ResearchService(db)`，调用：

```python
await service.run(payload.question, payload.depth)
```

主流程在 `apps/api/app/services/research_service.py`：

1. `RunLogger.create_run(question, depth)`
   - 创建状态为 `running` 的 `ResearchRun`。

2. `create_research_plan(question, depth, agent)`
   - 调用 `ResearcherAgent.create_research_plan`。
   - 有 OpenAI key 时用 planner prompt 生成 JSON。
   - 没有 key 或调用失败时用 `_fallback_plan`。

3. `generate_search_queries(plan, depth)`
   - 从 plan 取 `search_queries`。
   - 按深度裁剪查询数量。

4. `search_sources(queries, depth, provider)`
   - 通过 `SearchProvider.search(query, max_results)` 搜索。
   - 按 URL 去重。
   - `quick/standard/deep` 分别读取不同数量来源。

5. `read_sources(search_results, depth, reader)`
   - `mock://` URL 从内置 mock 文档读取。
   - `http(s)://` URL 用 httpx 抓取，再用 BeautifulSoup 提取正文。
   - 读取失败不会中断整个 run，会返回 `read_status="failed"` 并记录 `error`。

6. `summarize_sources(sources, question, agent)`
   - 只处理成功读取且有正文的来源。
   - 调用 `ResearcherAgent.create_source_note`。
   - 有 OpenAI key 时使用 source note prompt。
   - 没有 key 或调用失败时用 `_fallback_source_note`。

7. `synthesize_report(question, plan, notes, sources, agent)`
   - 调用 `ResearcherAgent.write_report`。
   - 有 OpenAI key 时使用 report writer prompt。
   - 没有 key 或调用失败时用 `_fallback_report`。
   - OpenAI 报告会经过 `_sanitize_report_urls`，移除未成功读取来源中的 URL。

8. `persist_run(...)`
   - 每个阶段都会保存中间结果。
   - 成功时最终状态为 `completed`。
   - 异常时最终状态为 `failed`，并尽量生成保守 fallback report。

## 6. 深度参数

深度配置在 `research_service.py` 的 `DEPTH_LIMITS`：

```python
DEPTH_LIMITS = {
    "quick": {"queries": 2, "sources": 3, "per_query": 2},
    "standard": {"queries": 4, "sources": 6, "per_query": 3},
    "deep": {"queries": 6, "sources": 10, "per_query": 4},
}
```

V0.1 中 `deep` 不是复杂多轮研究，只是扩大查询和来源数量。

## 7. 数据模型

ORM 模型是 `apps/api/app/models/research_run.py` 中的 `ResearchRun`。

字段：

- `id`: string primary key，例如 `run_xxx`
- `question`: 原始问题
- `depth`: `quick | standard | deep`
- `status`: `running | completed | failed`
- `plan_json`: JSON text
- `search_results_json`: JSON text
- `sources_json`: JSON text
- `notes_json`: JSON text
- `final_report_markdown`: text
- `errors_json`: JSON text
- `created_at`
- `updated_at`

当前设计故意使用 JSON text 保存复杂字段，方便 V0.1 快速迭代。未来如果要 PostgreSQL 化或做统计/筛选，可以把 plan、sources、notes 拆成独立表。

## 8. API 契约

### GET `/health`

返回：

```json
{"status": "ok"}
```

### POST `/research/runs`

请求：

```json
{
  "question": "帮我研究一下 MCP 的安全风险",
  "depth": "quick"
}
```

响应：

```json
{
  "run_id": "run_xxx",
  "status": "completed",
  "report_markdown": "# ..."
}
```

V0.1 是同步执行。后续如果改异步队列，建议保持此路由语义不变或新增 async endpoint。

### GET `/research/runs`

返回 `ResearchRunListItem[]`，供历史页使用。

### GET `/research/runs/{run_id}`

返回完整 `ResearchRunDetail`：

- plan
- search_results
- sources
- notes
- final_report_markdown
- errors

## 9. Agent 与 Prompt 设计

Prompt 定义在 `apps/api/app/agents/prompts.py`：

- `RESEARCH_PLANNER_PROMPT`
  - 输入用户问题和深度。
  - 输出 JSON research plan。

- `SOURCE_NOTE_PROMPT`
  - 输入单个已读取来源正文和用户问题。
  - 输出 JSON source note。

- `REPORT_WRITER_PROMPT`
  - 输入 plan、sources、notes。
  - 输出中文 Markdown 报告。
  - 要求不能编造来源，证据不足必须明确说明。

LLM 调用集中在 `ResearcherAgent`：

- `_complete_json(...)`
- `_complete_text(...)`
- `_sanitize_report_urls(...)`

后续迁移 OpenAI Agents SDK 时，优先改 `ResearcherAgent` 和 tools 边界，不要让 SDK 细节泄漏到 router 或 frontend。

## 10. 搜索模块

搜索抽象是 `SearchProvider`：

```python
class SearchProvider(ABC):
    name: str

    @abstractmethod
    async def search(self, query: str, max_results: int) -> list[SearchResult]:
        ...
```

现有 provider：

- `MockSearchProvider`
  - 默认使用。
  - 返回 `mock://...` URL。
  - 保证无 API key 时也能跑通完整流程。

- `TavilySearchProvider`
  - 当 `SEARCH_PROVIDER=tavily` 且配置 `TAVILY_API_KEY` 时可用。

provider 选择在 `tools/search/factory.py`。

后续增加 Exa、Brave、SerpAPI 时，建议：

1. 新增 `tools/search/{provider}_search.py`。
2. 实现 `SearchProvider`。
3. 在 `factory.py` 中接入。
4. 保持 `SearchResult` schema 不变。

## 11. 网页读取模块

`WebReader` 位于 `apps/api/app/tools/reader/web_reader.py`。

行为：

- `mock://...`
  - 从 `MOCK_DOCUMENTS` 中读取标题、作者、发布日期和正文。

- `http(s)://...`
  - 使用 httpx GET。
  - BeautifulSoup 清理 `script/style/noscript/svg`。
  - 优先从 `article`、`main`、`body` 中提取 `p/li/h2/h3` 文本。

失败处理：

- fetch 或 parse 失败返回 `SourceDocument(read_status="failed", error="...")`。
- 不抛出导致整个 run 崩溃的异常。

## 12. 前端页面流

前端 API client 在 `apps/web/lib/api.ts`，所有请求都走：

```ts
const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
```

页面：

- `/`
  - `ResearchForm` 提交问题和深度。
  - 成功后 `router.push("/runs/{run_id}")`。

- `/runs`
  - 服务端组件调用 `listResearchRuns()`。
  - 显示历史任务。

- `/runs/[id]`
  - 服务端组件调用 `getResearchRun(id)`。
  - 依次展示问题、状态、计划、来源、笔记和最终报告。

展示组件：

- `RunStatus`
- `PlanViewer`
- `SourceList`
- `ReportViewer`

## 13. 配置与环境变量

根目录 `.env.example` 是环境变量模板。

后端：

- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `DATABASE_URL`
- `SEARCH_PROVIDER`
- `TAVILY_API_KEY`
- `EXA_API_KEY`
- `BRAVE_SEARCH_API_KEY`
- `SERPAPI_API_KEY`

前端：

- `NEXT_PUBLIC_API_BASE_URL`

安全原则：

- 真实 API key 不进入 Git。
- 前端不读取 OpenAI/search API key。
- 所有 LLM 和搜索请求必须走后端。

## 14. 测试与验证

后端测试：

- `app/tests/test_health.py`
  - 验证 `/health`。

- `app/tests/test_research_flow.py`
  - 验证 fallback plan 字段。
  - 验证 mock search。
  - 验证完整 research run 可以执行并保存。

常用命令：

```bash
cd apps/api
pytest
```

前端验证：

```bash
cd apps/web
npm run typecheck
npm run lint
npm run build
```

本项目最近一次验证结果：

- 后端 `pytest`: 4 passed。
- 前端 `typecheck`: passed。
- 前端 `lint`: passed。
- 前端 `build`: passed。

## 15. 常见修改路径

### 改研究流程

优先看：

- `apps/api/app/services/research_service.py`
- `apps/api/app/agents/researcher.py`
- `apps/api/app/agents/prompts.py`

不要把 pipeline 逻辑塞进 router。

### 改数据结构

优先看：

- `apps/api/app/schemas/research.py`
- `apps/api/app/models/research_run.py`
- `apps/api/app/services/run_logger.py`
- `apps/web/lib/types.ts`

后端 schema 变更后，记得同步前端类型。

### 接入新搜索 provider

优先看：

- `apps/api/app/tools/search/base.py`
- `apps/api/app/tools/search/factory.py`

新增 provider 时保持 `SearchResult` 输出一致。

### 改报告格式

优先看：

- `REPORT_WRITER_PROMPT`
- `ResearcherAgent._fallback_report`
- `ReportViewer`

### 改 UI

优先看：

- `apps/web/app/page.tsx`
- `apps/web/app/runs/page.tsx`
- `apps/web/app/runs/[id]/page.tsx`
- `apps/web/components/*`
- `apps/web/app/globals.css`

## 16. 当前设计限制

- research run 是同步执行，长任务会阻塞 HTTP 请求。
- 没有后台任务队列、重试队列或任务取消。
- fallback note/report 只是确定性简单逻辑，不等同于高质量研究。
- 默认 mock search 不代表真实互联网结果。
- web reader 对复杂网页、JS 渲染页面、登录页面、PDF 不做高级处理。
- SQLite JSON text 适合 V0.1，不适合复杂筛选和分析。
- 引用链还不是严格的 claim -> evidence -> source 三元映射。

## 17. 推荐后续路线

优先级从高到低：

1. 异步任务化
   - `POST /research/runs` 快速返回 `running`。
   - 前端轮询详情接口。
   - 后端引入队列或 background task。

2. 严格证据映射
   - Source note 中增加 claim/evidence/source 的结构化关系。
   - 报告合成阶段只允许引用已映射 evidence。

3. 真实搜索 provider
   - 完善 Tavily。
   - 增加 Exa、Brave、SerpAPI。

4. 数据库迁移
   - SQLite -> PostgreSQL。
   - JSON text -> 独立表。

5. OpenAI Agents SDK
   - 将 search/read/summarize/report 显式建模为 tools 或 agent steps。
   - 增加 tracing 和可观测性。

6. 部署
   - Web: Vercel。
   - API: Render/Railway/Fly.io。
   - DB: Neon/PostgreSQL。

## 18. 快速心智模型

把当前系统理解成一个同步 pipeline：

```text
Question + Depth
  -> ResearchPlan
  -> SearchResult[]
  -> SourceDocument[]
  -> SourceNote[]
  -> Markdown Report
  -> ResearchRun persisted in SQLite
```

前端只是输入、导航和展示；后端负责所有研究、LLM、搜索、读取和持久化。

如果后续 AI 只需要改一个功能，优先从本报告的“常见修改路径”定位文件，而不是通读全仓库。
