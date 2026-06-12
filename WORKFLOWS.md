# Research Agent 常见工作流

先读 `AGENTS.md` 和 `PROJECT_MAP.md`，再按任务类型进入下面的工作流。每个工作流都只列最小必要路径，避免无目的全仓扫描。

## 改研究流程

适用：调整 plan -> search -> read -> note -> report 的步骤、深度限制、失败处理或阶段持久化。

先读：

- `apps/api/app/services/research_service.py`
- `apps/api/app/services/run_logger.py`
- `apps/api/app/schemas/research.py`

实施规则：

- 主流程继续放在 `ResearchService`。
- 阶段性结果通过 `RunLogger` 保存，避免只在内存里维护 run 状态。
- 单个来源读取失败不应导致整个 run 失败，除非需求明确改变。
- 如果修改 `Depth`、source、note 或 report 的结构，同步检查前端类型和展示组件。

验证：

```bash
cd apps/api
pytest
```

## 接入搜索 provider

适用：增加 Exa、Brave Search、SerpAPI，或完善 Tavily。

先读：

- `apps/api/app/tools/search/base.py`
- `apps/api/app/tools/search/factory.py`
- `apps/api/app/tools/search/mock_search.py`
- `apps/api/app/tools/search/tavily_search.py`

实施规则：

- 新 provider 新建在 `apps/api/app/tools/search/`。
- 实现 `SearchProvider.search(query, max_results)`。
- 输出仍使用现有 `SearchResult` schema。
- provider 选择只改 `factory.py` 和配置，不让 router 或前端知道第三方 SDK 细节。
- API key 只从后端环境变量读取。

验证：

```bash
cd apps/api
pytest
```

## 改 prompt 或报告质量

适用：改变研究计划、source note、最终报告的格式或质量要求。

先读：

- `apps/api/app/agents/prompts.py`
- `apps/api/app/agents/researcher.py`
- `apps/api/app/utils/markdown.py`
- `apps/web/components/ReportViewer.tsx`

实施规则：

- prompt 输出结构变更时，同步 Pydantic schema、fallback 逻辑和前端类型。
- OpenAI 路径和 fallback 路径都要保持可运行。
- 最终报告只能引用已成功读取的来源；证据不足时要明确说明。

验证：

```bash
cd apps/api
pytest
```

如改了前端展示：

```bash
cd apps/web
npm run typecheck
npm run lint
```

## 改 API、schema 或数据结构

适用：新增字段、拆分对象、修改 run detail 或 list response。

先读：

- `apps/api/app/schemas/research.py`
- `apps/api/app/models/research_run.py`
- `apps/api/app/services/run_logger.py`
- `apps/web/lib/types.ts`
- `apps/web/lib/api.ts`

实施规则：

- 后端 schema 是 API 契约源头。
- ORM 变更要考虑已有 SQLite 数据的兼容性；V0.1 暂无迁移框架。
- 前端 `lib/types.ts` 必须同步。
- 详情页和列表页需要分别检查。

验证：

```bash
cd apps/api
pytest
```

```bash
cd apps/web
npm run typecheck
npm run lint
```

## 改前端 UI

适用：首页、历史页、详情页、组件展示、样式调整。

先读：

- `apps/web/app/page.tsx`
- `apps/web/app/runs/page.tsx`
- `apps/web/app/runs/[id]/page.tsx`
- `apps/web/components/`
- `apps/web/app/globals.css`
- `apps/web/lib/types.ts`

实施规则：

- 前端只通过 `apps/web/lib/api.ts` 调用后端。
- 不把 OpenAI/search API key 或 server-only 逻辑带到前端。
- 状态展示、空状态、错误状态要和同步 run 的现状一致。
- 本地页面交互检查优先使用 Browser 插件，见 `SKILL_ROUTING.md`。

验证：

```bash
cd apps/web
npm run typecheck
npm run lint
npm run build
```

## 异步任务化

适用：把当前同步 `POST /research/runs` 改为快速返回 `running`，后台执行 research run。

先读：

- `apps/api/app/routers/research.py`
- `apps/api/app/services/research_service.py`
- `apps/api/app/services/run_logger.py`
- `apps/web/components/ResearchForm.tsx`
- `apps/web/app/runs/[id]/page.tsx`

实施规则：

- 尽量保持现有 API 语义；必要时新增 endpoint，不轻易破坏旧调用。
- run 状态至少覆盖 `running`、`completed`、`failed`。
- 前端需要轮询或刷新详情页状态。
- 后端失败路径要保存错误和可展示的保守结果。

验证：

```bash
cd apps/api
pytest
```

```bash
cd apps/web
npm run typecheck
npm run lint
npm run build
```

## 部署准备

适用：Vercel、Render、Railway、Fly.io、Neon/PostgreSQL 或生产环境配置。

先读：

- `README.md`
- `.env.example`
- `apps/api/app/config.py`
- `apps/api/app/database.py`
- `apps/web/next.config.js`

实施规则：

- 不提交真实密钥。
- 前端只配置 `NEXT_PUBLIC_API_BASE_URL`。
- 后端密钥只通过服务端环境变量注入。
- PostgreSQL 化前先确认 ORM、连接字符串和迁移策略。

验证：

```bash
cd apps/api
pytest
```

```bash
cd apps/web
npm run build
```
