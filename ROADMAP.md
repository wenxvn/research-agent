# Research Agent 路线图

本路线图把 V0.1 的后续方向整理成可执行 backlog。选择下一步功能时先看这里，再进入 `WORKFLOWS.md` 的对应工作流。

## 当前阶段

V0.1 已经具备完整同步 research run：

- 输入问题和深度。
- 生成研究计划。
- mock search 或 Tavily search。
- 读取 mock/http 来源。
- 生成 source note。
- 合成中文 Markdown 报告。
- SQLite 保存历史。
- Next.js 展示首页、历史列表和详情页。

当前产品仍是个人研究员 Agent，不扩展到团队工作台、用户系统、付费系统或多 Agent 平台。

## Backlog

| Priority | 项目 | 目标 | 完成标准 |
| --- | --- | --- | --- |
| P0 | 异步任务化 | `POST /research/runs` 快速返回，后台执行长任务 | 前端可看到 `running`、`completed`、`failed` 状态并刷新详情 |
| P0 | 严格证据映射 | 建立 claim -> evidence -> source 的结构关系 | 报告引用只能来自已读取来源和已提取 evidence |
| P1 | 真实搜索 provider | 完善 Tavily，增加 Exa、Brave Search、SerpAPI | provider 可通过 `SEARCH_PROVIDER` 切换，测试覆盖 mock 和至少一个 adapter |
| P1 | 报告质量提升 | 改进 plan/note/report prompt 和 fallback 输出 | 无 OpenAI key 时仍可跑通，有 key 时引用更稳定 |
| P1 | 前端任务体验 | 增加运行状态、错误状态、刷新或轮询体验 | 用户能理解长任务进度和失败原因 |
| P2 | PostgreSQL / Neon | 从 SQLite JSON text 迁移到更适合部署和查询的数据库 | 连接配置清晰，数据模型有迁移策略 |
| P2 | OpenAI Agents SDK | 将 search/read/summarize/report 建模为更清晰的 tool 或 agent step | SDK 细节不泄漏到 router 或 frontend，保留 tracing 扩展点 |
| P2 | 部署 | 支持 Web + API + DB 的线上部署 | README 或部署文档说明 Vercel + Render/Railway/Fly.io + Neon 的环境变量 |

## 优先级原则

- 先提高 research run 的可靠性，再扩展工具数量。
- 先做证据链，再追求报告表达。
- 先保持个人工具简单可用，再考虑工作台、多用户或多 Agent。
- 新 provider、新数据库、新 SDK 都应保持现有抽象边界，不让第三方细节扩散到前端。

## 暂不做

- 用户系统、权限系统、付费系统。
- 团队 Agent 工作台。
- 多 Agent 协作框架。
- 复杂长期记忆。
- 默认 MCP 接入。
- 大规模爬虫或浏览器自动化采集。
- PDF、文件库、私有知识库解析，除非后续任务明确要求。

## 进入实现前

- 异步任务、证据映射、provider、schema、UI 或部署任务：先读 `WORKFLOWS.md`。
- 涉及 OpenAI 最新 API 或 Agents SDK：先按 `SKILL_ROUTING.md` 使用 `openai-docs`。
- 涉及本地页面交互验证：先按 `SKILL_ROUTING.md` 使用 Browser 插件。
