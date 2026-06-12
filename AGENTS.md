# Research Agent AI 开工协议

本文件是后续 AI Agent 或工程师进入本项目时的第一入口。目标是在不扫完整仓库的情况下，快速知道项目定位、架构边界、工作流、验证命令和 skill 使用规则。

## 先读顺序

1. `README.md`：项目目标、本地启动、环境变量和测试命令。
2. `PROJECT_MAP.md`：前端、后端、Agent、搜索、读取、数据库和数据流地图。
3. `WORKFLOWS.md`：按任务类型选择修改路径和验证方式。
4. `SKILL_ROUTING.md`：判断是否需要使用 skill，以及哪些 skill 在本项目中默认可用。
5. `ROADMAP.md`：需要选择下一步功能或判断优先级时阅读。
6. `TECHNICAL_REPORT.md`：需要更完整架构细节时阅读，不作为每次开工的必读长文档。

## 项目定位

Research Agent V0.1 是一个个人研究员 Agent。用户输入研究问题和研究深度后，系统同步执行一次 research run：生成计划、搜索资料、读取来源、提取来源笔记、合成中文 Markdown 报告，并保存历史。

当前阶段刻意保持范围克制：

- 不做 Agent 工作台。
- 不做多 Agent 协作。
- 不做登录、权限、付费系统。
- 不做复杂长期记忆。
- 不默认接入 MCP、PDF 解析或浏览器自动化。

## 开工规则

- 先按上面的文档顺序定位任务，不要无目的全仓扫描。
- 搜索代码时优先用 `rg` 和 `find`，只查和任务相关的路径。
- 不提交真实 `.env`、API key、数据库文件或本地缓存。
- 前端不直接接触 OpenAI 或搜索 provider 的密钥；这些能力必须留在后端。
- Router 保持薄层，research run 主流程放在 `ResearchService`。
- LLM 相关逻辑集中在 `ResearcherAgent` 和 prompts。
- 搜索 provider 必须通过 `SearchProvider` 抽象接入。
- 网页读取逻辑留在 `WebReader`。
- 后端 schema 变更后，同步检查 `apps/web/lib/types.ts` 和前端展示组件。

## 常用命令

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
npm run build
```

本地启动：

```bash
./scripts/start-mac.command
```

也可以分别启动：

```bash
cd apps/api
uvicorn app.main:app --reload --port 8000
```

```bash
cd apps/web
npm run dev
```

## 修改完成标准

- 文档、代码和命令中的路径真实存在。
- API 字段、schema 和前端类型保持一致。
- 没有把新功能塞进错误边界，例如把 pipeline 逻辑塞进 router。
- 根据修改范围运行最小必要验证：
  - 只改文档：`git diff --check`。
  - 改后端：`cd apps/api && pytest`。
  - 改前端：`cd apps/web && npm run typecheck && npm run lint`。
  - 改构建或路由：加跑 `cd apps/web && npm run build`。

## 任务入口

- 改研究流程、prompt、搜索 provider、数据结构、UI 或部署准备：先读 `WORKFLOWS.md`。
- 需要理解整体系统：先读 `PROJECT_MAP.md`，再读 `TECHNICAL_REPORT.md`。
- 需要决定下一步功能优先级：读 `ROADMAP.md`。
- 任务提到 OpenAI、浏览器测试、图片生成、创建 skill 或 plugin：先读 `SKILL_ROUTING.md`。
