---
name: agent-memory
description: 创建、同步、精简或读取项目 AGENTS.md / CLAUDE.md；接手项目、交接或切换 AI 工具时读取项目上下文。模块自描述用 code-self-describe。
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion
---

# 记忆文件管理

管理 AI Agent 记忆文件（AGENTS.md / CLAUDE.md），支持更新和重构操作。

## 边界与完成条件

- AGENTS.md 是跨工具通用指令的编辑点；项目事实仍以配置、代码和权威文档为依据。CLAUDE.md 用 `@AGENTS.md` 导入，已有补充区不覆盖。
- 先读目标文件，再核对本次变更涉及的信息源。首次创建或全量同步才扩大扫描；模板章节可按需省略。
- 用户已明确要求更新、精简或重组，且目标和范围清楚时，完成可恢复编辑及验证，不重复请求同一授权。仅提出建议或只读审查时不写入。
- 涉及删除仍有效的用户规则、改变项目决策或无法核实的事实时，先展示具体差异并询问；其余已授权且不依赖答案的工作继续。
- 完成时核对事实来源、用户规则、frontmatter、导入与链接及 60 行上限，展示差异和未决项。静态检查不等于已验证代理行为。

## 按需参考

- 筛选与精简内容：[best-practices.md](templates/best-practices.md)。
- 首次创建或重组：[memory-template.md](templates/memory-template.md)。

接受中英文提问，中文回复。

## 运行模式

```bash
/agent-memory                    → 智能检测（AGENTS.md 存在？需要更新？）
```

用户说「同步一下」「更新记忆文件」→ 更新模式（从项目源提取信息，更新 AGENTS.md）；说「整理」「重组结构」→ 重组模式（按最佳实践重组现有 AGENTS.md）；说「先看看项目」「接手」「交接」→ 读取模式；没说清 → 智能检测。委托方在握手 task 写「更新」或「重组」。

| 模式 | 读取项目 | 写入文件 | 适用场景 |
|------|----------|----------|----------|
| 智能检测 | 见[智能检测流程](#智能检测流程) | 仅 AGENTS.md 不存在或只有 frontmatter 没有正文时首次创建；其余只建议模式，不写 | 不确定时 |
| 更新 | ✅ | AGENTS.md + CLAUDE.md（若缺失） | 阶段性工作完成后同步 |
| 重组 | ✅ | AGENTS.md + CLAUDE.md | 记忆文件结构混乱时重组 |
| 读取 | 读 AGENTS.md。有 `docs/devdocs/` 时再读 `00-baseline.md` 和 `docs/codebase-insight.md`（各在存在时）、`.keel/bin/keel list adr --guard`，跑 `.keel/bin/keel next` | ❌ 不写 | 接手项目、切换工具 |

### 智能检测流程

```text
检测 AGENTS.md 是否存在
        │
        ├── 不存在，或只有 frontmatter 没有正文 → 扫描项目源，首次创建 AGENTS.md + CLAUDE.md
        │
        └── 存在 → 分析内容状态
                    ├── 信息过时 → 建议更新
                    └── 结构混乱 → 建议重组
```

## 信息提取分层

### 通用提取（所有项目）

| 来源 | 提取内容 |
|------|----------|
| package.json / go.mod / Cargo.toml | 技术栈、运行命令 |
| README.md | 项目概述 |
| git log | 提交约定 |
| 代码结构 | 关键目录、入口文件 |

### keel 增强提取（有 docs/devdocs/ 时）

| 来源 | 提取内容 |
|------|----------|
| `00-baseline.md` | 项目目的与边界、代码外部的硬约束 |
| `docs/codebase-insight.md` | 技术栈、关键模块 |
| `.keel/bin/keel list adr` | 已采纳的架构决策摘要 |
| `01-requirements.md`（有进行中的需求时） | 领域术语：需求收尾后 01 就删了，要长期用的在这之前写进来 |

**工作流路由节(幂等补节)**:`docs/devdocs/` 存在且 AGENTS.md 缺「工作流路由」节 → 按 [memory-template.md](templates/memory-template.md) 补入(带 `<!-- agent-memory:managed -->` 标记);节已存在且带该标记 → 按模板补齐缺失的约束行,项目自定义行保留,与模板措辞冲突的行展示差异请求确认;节已存在但无标记 → 保留原文不覆盖(用户自定义优先)。

**60 行硬限处理**：计行超限时，先压缩带 `<!-- agent-memory:managed -->` 标记的可再生章节。用户已授权精简或重组时，可在其指定范围内保留语义地压缩正文；否则需裁剪未受管章节时，展示候选差异并请求确认。无法在保留有效规则的前提下达标时，保留原文件并报告待决项。

## 更新模式工作流程

```text
1. 扫描项目信息源
   ├── 通用提取（包管理器、README、git、代码结构）
   └── keel 增强提取（若 `docs/devdocs/` 存在）
   │
   ▼
1.5 检查 AGENTS.md 是否存在
   ├── 不存在，或只有 frontmatter 没有正文 → 使用 memory-template.md 创建（frontmatter 原样留在最前）
   └── 存在 → 增量更新
   │
   ▼
2. 提取精华
   ├── 技术栈
   ├── 架构决策摘要（若有）
   ├── 领域术语
   └── 运行命令
   │
   ▼
2.5 按 best-practices.md 筛选
   ├── 内容筛选标准：应写入 vs 不应写入
   └── 质量守则
   │
   ▼
3. 更新 AGENTS.md（使用 templates/memory-template.md）
   └── 若文件首部已有 `---...---` frontmatter 块,本步骤只在该块之后的内容范围内操作,不移动/改写/吞掉该块(即使模板「首次创建时内容」首行恰好也是 HTML 注释,与真实 frontmatter 不可混淆)
   │
   ▼
4. 确保 CLAUDE.md 存在（若缺失则创建导入文件；已存在则跳过，不覆盖补充区）
```

### 发布状态写入(可选)

调用方可在握手 `inputs.release_status`（`unreleased` / `released`）传入用户对「项目发布过吗」的回答。传入时写进「约定」节的「发布状态」一行，来源是用户当面确认。未传入时不问、不猜：文件里已有该行就保留，没有就不写。

### 分流规则

| 信息类型 | 目标位置 | 理由 |
|----------|----------|------|
| 技术栈、运行命令 | AGENTS.md | 跨工具通用，每次会话都需要 |
| 架构决策 (ADR) 摘要 | AGENTS.md | 防止重复询问 |
| 活跃任务 + 进度 | 任务台账，用 `.keel/bin/keel next` 看；不写进 AGENTS.md | 避免重复维护易过时快照 |
| 领域术语、业务边界 | AGENTS.md | 高频稳定，防止误解 |
| 代码约定、提交格式 | AGENTS.md | 跨工具一致 |
| **发布状态 + 版本与进度约定** | AGENTS.md「约定」节 | 自己造的现状，代码里读不出来；所有 skill 都要据此决定怎么表达进度 |
| 完整需求/设计/测试详情 | 留在 `docs/devdocs/` | 太详细，不适合记忆文件 |

## 重组模式工作流程

```text
1. 读取现有 AGENTS.md
   │
   ▼
2. 按 best-practices.md 检测不规范项
   ├── 行数限制（≤ 60 行）
   ├── 工具无关性
   ├── 章节是否服务当前任务（不为套模板重排）
   ├── 反模式检测
   └── 缺失章节
   │
   ▼
3. 按 templates/memory-template.md 重组
   │
   ▼
4. 按已授权范围重组并核对差异；需改变有效用户规则时先展示差异并确认
   │
   ▼
5. 确保 CLAUDE.md 存在（若缺失则创建导入文件；已存在则跳过）
```

## 输出文件

### AGENTS.md

- 位置：项目根目录
- 模板：[templates/memory-template.md](templates/memory-template.md)
- 约束：不超过 60 行，工具无关
- 文件首部的 frontmatter 整块原样保留：`workspace:` 块归 [/workspace-topology](../workspace-topology/SKILL.md)，存量 `devdocs:` 块不读不改

### CLAUDE.md

- 位置：项目根目录
- 结构：`@AGENTS.md` 导入 + Claude Code 专属补充区
- 创建时机：AGENTS.md 首次生成时一并创建；已存在则不覆盖
- 补充区由用户手动维护，`/agent-memory` 不修改

## 约束

### 内容约束

- [ ] **AGENTS.md 不超过 60 行**
- [ ] **AGENTS.md 不包含特定 AI 工具的专属语法**
- [ ] **CLAUDE.md 通过 @AGENTS.md 导入通用信息**（首次创建后不覆盖）
- [ ] **AGENTS.md 首部 frontmatter 整块原样保留**，不读不改不新增（含 `workspace:` 块的键序和缩进）

### 质量守则

写入 AGENTS.md 前按 [best-practices.md](templates/best-practices.md) 检查：
- 质量守则
- 内容筛选标准（应写入 vs 不应写入）

### 操作约束

- [ ] 可删则删，优先命令、约束、检查点
- [ ] 按「边界与完成条件」处理授权；不把用户已经要求的重组再变成一次确认门

## 子 Agent 摘要格式（yaml-summary-v1）

按 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 返回。由编排层（pipeline init、retrofit）委托时使用。超出行数上限待确认时返回 `partial`，并在 blockers 写明。`summary.details` 私有字段：

```yaml
{routing_section: added | kept | skipped, lines: 58}
```

## 模板引用

- AGENTS.md 模板：[templates/memory-template.md](templates/memory-template.md)
- 最佳实践：[templates/best-practices.md](templates/best-practices.md)
