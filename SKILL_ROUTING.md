# Research Agent Skill 路由规则

本项目已安装大量 skill，但 Research Agent 不需要为普通代码任务索引全部 skill。默认策略是白名单 + 明确触发：只有任务真的需要某类外部知识、浏览器验证或资产生成时，才读取对应 skill。

## 默认决策流程

1. 先读 `AGENTS.md`、`PROJECT_MAP.md` 和对应的 `WORKFLOWS.md`。
2. 判断任务是否命中下面的白名单触发条件。
3. 命中时只读取对应 skill 的 `SKILL.md`，再按需读取它引用的具体资源。
4. 未命中时，不扫 `~/.cc-switch/skills`，不建立 972 个 skill 的全量索引。
5. 只有用户点名某个 skill 或任务明确涉及某个第三方服务时，才考虑白名单外 skill。

## 默认白名单

### `openai-docs`

使用场景：

- 修改或选择 OpenAI 模型。
- 接入或迁移 OpenAI Agents SDK。
- 需要确认 OpenAI API、tool boundary、tracing、prompt upgrade 的当前官方做法。
- 用户要求引用 OpenAI 官方文档。

不使用场景：

- 普通 Python/TypeScript 重构。
- 只改本项目已有 prompt 文案，且不涉及最新 API 或 SDK 能力。

### `browser:control-in-app-browser` / Browser 插件

使用场景：

- 打开、检查或交互测试本地前端页面。
- 验证 `localhost:3000` 页面渲染、表单提交、导航、错误状态或截图。
- 前端视觉或交互改动完成后的人工可见验证。

不使用场景：

- 只跑 `npm run typecheck`、`npm run lint` 或 `npm run build`。
- 后端纯逻辑修改。

### `imagegen`

使用场景：

- 项目明确需要生成或编辑位图资产，例如产品图、插图、真实视觉背景、图标贴图。
- 用户要求创建图片或修改现有图片。

不使用场景：

- 当前 Research Agent 的普通 UI 开发。
- 简单 SVG、CSS、布局、图表或文本说明。
- 没有明确视觉资产需求的文档或代码任务。

### `skill-creator`

使用场景：

- 用户要求创建或更新一个 Codex skill。
- 需要把本项目的重复工作流沉淀成可复用 skill。

不使用场景：

- 只是在本项目文档里写 skill 使用规则。
- 普通代码实现、测试或 README 更新。

### `plugin-creator`

使用场景：

- 用户要求创建或更新 Codex plugin。
- 需要 scaffold plugin 目录、manifest、marketplace entry 或 plugin companion folders。

不使用场景：

- 只改 Research Agent 应用代码。
- 只记录 skill/plugin 的使用策略。

## 白名单外 skill

白名单外 skill 默认不用。只有满足任一条件时才读取：

- 用户明确点名该 skill。
- 任务明确涉及对应第三方产品或服务。
- 当前任务无法用项目代码和白名单 skill 解决，且该 skill 的描述明显匹配。

示例：

- 要接入 Neon，可考虑 Neon 相关 automation skill。
- 要接入 Brave Search API，优先从本项目 `SearchProvider` 抽象和官方 API 文档做起；只有需要自动操作某个服务控制台时才考虑 automation skill。
- 要处理 Excel、PPT、PDF 等文件，只有任务真的包含这些文件时才使用对应 skill。

## 安全和上下文规则

- 不读取与当前任务无关的大型 skill 文档。
- 不把第三方服务 automation skill 当作通用搜索或编码捷径。
- 不让外部 skill 的工作流覆盖本项目的架构边界。
- 涉及 API key、账号、浏览器表单提交或外部写操作时，遵守对应 skill 的确认和安全规则。
- skill 只能帮助选择工具和流程，最终代码仍要符合 `AGENTS.md`、`PROJECT_MAP.md` 和 `WORKFLOWS.md`。
