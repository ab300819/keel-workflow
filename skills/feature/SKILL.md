---
name: feature
description: 为已有 keel 项目追加或迭代功能，更新需求、设计、测试与任务。修复缺陷用 bugfix。
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion, Task
metadata:
  patterns: [pipeline, inversion]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# 新功能

在已有 keel 项目中追加新功能，确保编号延续、文档一致。

## 语言规则

- 支持中英文提问
- 统一中文回复

## 触发条件

- 用户要在已有项目中添加新功能
- 用户提到"增量"、"迭代"、"新增功能"、"追加需求"
- 用户要求扩展现有功能

## 前置条件

- 已存在 keel 文档目录：`docs/devdocs/`
- 存在 `01-requirements.md` **或** `00-baseline.md`

**有 `00-baseline.md` 且无 `01-requirements.md`（基线项目）时**：本 skill 创建 `01-requirements.md`，`F-001` 从这个新需求起。
存量代码不编号——基线项目的历史实现不进编号体系，只有基线之后的真实变更才有 F/REQ/AC。

如两者都不存在，建议：

- 新项目 → `/requirements`
- 已有代码无文档 → `/retrofit`（建立项目基线）

> ⛔ 这条前置条件曾写死「至少存在 `01-requirements.md`」，与 `/retrofit` 的「基线已建，无需改造」
> 终态构成死循环：想加新功能 → feature 说去跑 retrofit → retrofit 说基线已建 → 回到 feature。
> 基线项目必须能从这里进入。

## 快速开始

**一句话**: 在已有 keel 项目中追加新功能，自动编排需求/设计/测试/任务。

**最常见用法**: `/feature "功能描述"`（自动选档位）。想强制某档或少确认，直接说。

> **本 skill 是编排层，负责归一化。** 用户的自然语言（「别一步步问」「仔细点」）由它归一化为 `ceremony`（`fast` / `standard` / `deep`）写入委托握手，下传给 requirements / system-design / test-cases / dev-tasks；被委托方**只读该字段，不再自行解读用户原话**（[`task/intent-normalization`](../shared/constraints.md)）。
>
> ⚠️ **`ceremony` 与「轻量 / 完整模式」是两件事**：模式由**影响面**自动检测（决定产出哪些文档），`ceremony` 由**用户意图**归一化（决定问几次）。两者独立，不得互相推导。

**不适合?** 新项目→`/pipeline init`，修 Bug→`/bugfix`，已有代码无文档→`/retrofit`

## 运行模式

### 模式选择

```bash
/feature "功能描述"             → 自动检测模式（Lite/Standard/Deep）
/feature F-XX realign           → 只对齐 F-XX 关联产物（调度 `system-design` / `test-cases` / `dev-tasks` 各自的 `--realign`，握手里说明只处理与 F-XX 关联的内容，scope 取值以各自 `references/realign.md` 为准；任务侧用 `/dev-workflow F-XX --realign`）；共享契约见 [../pipeline/references/realign.md](../pipeline/references/realign.md)
```

### 模式对比

| 模式 | 适用场景 | 更新文档 | 上下文负载 | 验证强度 |
|------|----------|----------|------------|----------|
| 轻量模式 | 配置修改、UI 微调、简单字段 | 01 + 按需 03 + 04 + 00-feature-log（档位判定，不改 02） | 低 | 基础 |
| 完整模式 | 新模块、新接口 | 01 + 02 + 03 + 04 | 高（分步） | 标准 |
| 深度模式 | 跨模块架构变更、安全相关、核心数据模型 | 01 + 02 + 03 + 04 | 高（分步） | 强制 review + docs 对齐 |

### 自动模式检测（三档）

逐条判定下列信号，每条写「是 / 否 + 依据」：

- **是**：给文件路径、02 中的模块 / 接口 / 表名，或需求原文
- **否**：写明核对了什么（如 02 的模块清单、相关代码目录）
- ⛔ 只凭需求描述下的判定不算依据；依据不足的信号在判定表中标「依据不足」并写明缺什么，此时不给档位建议，列出三档交用户选

整张判定表随档位建议一起呈现，并记入 `00-feature-log.md` 本次条目（Lite 的设计环节记录即此表，见[轻量模式约束](#轻量模式约束)）。

```text
Deep 信号（任一命中 → 深度模式）：
[ ] 跨模块依赖变更（影响 ≥2 个现有模块的边界）
[ ] 安全相关变更（认证、授权、加密、敏感数据）
[ ] 核心数据模型/表结构变更
[ ] 架构模式变更（如新增中间件层、消息队列）

Standard 信号（任一命中 → 完整模式）：
[ ] 新增 API 接口
[ ] 数据模型变更（非核心表）
[ ] 组件间依赖变化
[ ] 第三方服务集成
[ ] 新增独立模块

Lite（以上均无）→ 轻量模式
```

```markdown
# Deep 示例
检测到高影响变更：
- 跨模块：是 —— 改 AuthModule ↔ UserModule 边界（02 §3 模块关系；src/auth/session.ts 调用 src/user/）
- 安全相关：是 —— 需求原文「登录改为短信验证码」
- 其余信号：否 —— 02 数据模型表无改动，未新增中间件

建议使用深度模式（强制 review + docs 验证）。[深度/完整/轻量]

# Standard 示例
检测到架构变更：
- 新增 API 接口：是 —— 需求原文「提供偏好设置读写接口」，02 接口清单无 UserPreferenceAPI
- Deep 信号：均否 —— 只动 UserModule（02 §3），不涉及认证与核心表

建议使用完整模式。[完整/轻量]
```

⛔ **基线项目的首个需求强制走完整/标准档**：`docs/devdocs/00-baseline.md` 存在且无 `01-requirements.md` 时，
自动档位检测结果一律提升至标准档。轻量模式 Step 1 要读 `01-requirements.md` 取 AC 最大编号、
且约束「不新建 F-XXX 仅追加到现有功能」——基线项目两者都不成立。Lite 从第二个需求起可用。

## 核心理念

```text
新功能开发 = 延续编号 + 追加文档 + 影响分析 + 回归保护
```

## 轻量模式流程

```text
1. 扫描编号
   │
   ├── 按 01 编号扫描获取 AC 最大编号（见下方约束）
   └── T 编号由 `.keel/bin/keel task add` 分配，⛔ 不扫描
   │
   ▼
2. 收集需求（简化）
   │
   └── 验收标准（AC 级别）
   │
   ▼
3. 追加文档
   │
   ├── 01-requirements.md → 追加 AC（挂载到现有 F/REQ）
   ├── 03-test-*.md → 每条新行为型 AC 追加最小用例条目 + 追溯矩阵行
   ├── 04-dev-tasks*.md → 追加少量任务（每个先 `.keel/bin/keel task add`）
   └── 00-feature-log.md → 追加本次条目，含档位判定表（全部信号为「否」及依据）
   │
   ▼
4. 用户确认
   │
   ▼
4.5 就绪检查 → 委托 /verify --readiness（规则同完整模式 Step 4.5）
```

### 轻量模式约束

- **Step 1-4 为文档阶段，仅产出 `docs/devdocs/` 下的 Markdown 文档，不编写实现代码；需要编码时必须通过 Step 6 衔接 `/dev-workflow`**
- 不新建 F-XXX（目标），仅追加 AC 到现有目标，按 [01 编号扫描](../requirements/references/incremental-mode.md#编号扫描) 续编
- 设计环节照走、深度从简：不改 02 正文，设计结论即档位判定表（信号逐条「否 + 依据」，或「依据不足」而用户选了 Lite），记入 `00-feature-log.md`；后续任何一步发现某条信号实为「是」→ 停下改走标准档
- 03 按 [义务按档计算](../shared/constraints.md#义务按档计算) 追加最小条目：每条新行为型 AC 至少一条用例（编号 + 关联 AC + 一句预期），并补追溯矩阵行，格式沿用 `/test-cases` 的用例表；
  不做完整测试设计，无需调用 `/test-cases`。任务卡引用的测试编号 ⛔ 必须已在 03 定义——
  下游（Test Agent、追溯检查、readiness）的用例定义只从 03 取。仅在需要新增或引用测试且缺少 03 时改走标准档
- 任务直接追加到 04，无需调用 dev-tasks；判断任务量超出轻量范围时停下改走标准档，并向用户写明依据（预计任务数、涉及文件）
- **里程碑归属自动继承**：轻量任务挂在现有 F 上，该 F 在 `01` §2 的「归属里程碑」值即它的段。⛔ 不在任务卡另写 M（§2 归属列是唯一权威源）；⛔ 不因为轻量模式绕过分段执行
- 任务必须遵循 TAR 原则格式

### ⚠️ 轻量模式追溯警告

轻量模式不改 02 正文（设计结论只在 `00-feature-log.md` 的档位判定表里），03 只有最小用例条目，**追溯链在设计层偏薄、测试层偏薄**。涉及行为型 AC 时，Step 4 用户确认须显示以下警告：

```
⚠️ 轻量模式未更新 02 设计文档（设计结论见 00-feature-log 档位判定表），测试用例只有最小条目，追溯链不完整。
需要时在开发前补齐：
  - /system-design（补充设计）
  - /test-cases（补充完整测试设计）
或切换到完整模式：/feature "功能描述"
```

## 完整模式流程（分步编排）

> **核心变更**：不再一次性更新 4 份文档，而是分步执行，每步确认后再进入下一步。

```text
┌─────────────────────────────────────────────────────────────┐
│  Step 0: 扫描现有文档，获取编号和架构摘要                    │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 1: 需求追加                                           │
│  ├── 收集新功能描述                                         │
│  ├── 追加 01-requirements.md（F/REQ/AC）                    │
│  └── ✅ 用户确认                                            │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 2: 设计追加                                           │
│  ├── 影响分析（模块/接口/数据）                             │
│  ├── 追加 02-system-design*.md                              │
│  └── ✅ 用户确认                                            │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 3: 测试追加                                           │
│  ├── 根据新增 AC 设计测试用例                               │
│  ├── 追加 03-test-cases*.md + 更新追溯矩阵                  │
│  └── ✅ 用户确认                                            │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 4: 任务追加                                           │
│  ├── 根据设计和测试拆分开发任务                             │
│  ├── 追加 04-dev-tasks*.md（先 .keel/bin/keel task add 取编号）│
│  └── ✅ 用户确认                                            │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 5: 生成功能日志                                       │
│  └── 更新 00-feature-log.md                                 │
└─────────────────────────────────────────────────────────────┘
```

### 分步执行优势

| 问题 | 传统方式 | 分步编排 |
|------|----------|----------|
| 编号重复 | 一次维护 4 份编号，易出错 | 每步只关注当前文档编号 |
| 漏更新 | 上下文过长，易遗漏 | 每步确认，不遗漏 |
| 追溯不完整 | 难以保证 AC→测试 完整性 | Step 3 专注追溯矩阵 |
| 回滚困难 | 全量修改难回滚 | 可在任意步骤终止 |

## 完整模式步骤详解

完整模式 Step 0-6 详细委托规范（输入/输出/确认点/子 Agent 调度）见 [references/full-mode-steps.md](references/full-mode-steps.md)。

要点摘要：
- Step 0 扫描编号 + 架构摘要
- Step 1-4 分别委托 `/requirements` / `/system-design` / `/test-cases` / `/dev-tasks`（必须 Task tool 子 Agent）
- Step 4.5 委托 `/verify --readiness` 作为开发前质量关卡
- Step 5 生成 `00-feature-log.md`（模板见 [templates/feature-log-template.md](templates/feature-log-template.md)）
- Step 6 可选衔接 `/dev-workflow`（深度模式自动 `--review` + 完成后 `--docs` 校验）

**编排原则**：上下文隔离 + 摘要传递 + 异常回退 + 不自行排障。

## Skill 协作

| 阶段 | 协作 Skill | 说明 |
|------|-----------|------|
| 需求追加 | `/requirements` | **完整模式必须委托**（增量更新） |
| 设计追加 | `/system-design` | **完整模式必须委托**（增量更新） |
| 测试追加 | `/test-cases` | **完整模式必须委托**（增量更新 + 矩阵） |
| 任务追加 | `/dev-tasks` | **完整模式必须委托** |
| 就绪检查 | `/verify --readiness` | **所有模式必须委托**（Step 4.5 质量关卡） |
| 开发实现 | `/dev-workflow` | Step 6 自动衔接（用户可跳过） |
| 编码约束 | `/code-quality`, `/testing-guide` | 编码阶段 |

> **编排器边界**：`feature` 是纯编排器，负责步骤编排、确认流程、功能日志。
> 完整 / 深度模式下，需求、设计、测试、任务内容全部由对应的专项 Skill 负责，本 Skill 不复制其逻辑；
> 轻量模式只按专项 Skill 的既有格式直接追加最小条目（见轻量模式约束），产物要求不变。

## 约束

### 编号约束

- [ ] **必须延续现有编号，不得重复**
- [ ] **必须先扫描现有文档获取最大编号**

### 文档约束

- [ ] **追加内容必须标注功能版本和日期**
- [ ] **不得删除或覆盖现有内容**

### 分步编排约束（完整模式）

- [ ] **工作区拓扑**：上层握手未带 `workspace_context`（用户直接调 `/feature`）时，开头调一次 `/workspace-topology inspect` 并随握手下传；已带则沿用（[constraints.md §3](../shared/constraints.md) `task/workspace-context`）

- [ ] **默认每步完成后等待用户确认**
- [ ] **不得跳过步骤（除非用户明确要求）**
- [ ] 步骤间传递的信息仅限：新增编号列表
- [ ] **完整模式 Step 1-4、Step 4.5、Step 6 必须通过 Task tool 启动子 Agent**
- [ ] **步骤间只传递 YAML 摘要 + 编号列表，不传递文档全文**
- [ ] **⛔ 禁止继续：文档阶段（Step 0-5）不得产出实现代码**（恢复方式：将代码产出移至 Step 6 dev-workflow 委托）

### 轻量模式约束

- [ ] **仅更新 01-requirements.md、03-test-*.md（按需追加最小用例条目）、04-dev-tasks.md 和 00-feature-log.md（含档位判定表）**
- [ ] **进入 dev-workflow 前通过 `/verify --readiness`**
- [ ] **不新建 F-XXX，仅追加 AC 到现有功能**
- [ ] 检测到架构影响时必须提示用户

### 深度模式约束

- [ ] **dev-workflow 衔接时自动附加 `--review`**（所有任务强制对抗式验证）
- [ ] **开发完成后自动执行 `/verify --docs`**（文档层间对齐）
- [ ] 检测到 Deep 信号时必须提示用户确认模式选择
- [ ] Deep 信号：跨模块边界变更、安全相关、核心数据模型、架构模式变更

### 影响分析约束

- [ ] **修改现有接口必须说明向后兼容性**
- [ ] **必须列出回归风险点**
- [ ] 高影响变更需用户确认

### 追溯约束（完整模式）

- [ ] **新增 F-XXX 必须有对应 REQ-XXX 和 AC-XXX**
- [ ] **新增行为型 AC-XXX 必须有对应测试用例**（按 [义务按档计算](../shared/constraints.md#义务按档计算)）
- [ ] 必须更新追溯矩阵

## 特殊情况

| 情况 | 处理 |
|------|------|
| 文档结构不完整 | 提示缺失文档，建议 `/retrofit` 补全 |
| 大规模功能（>3 目标） | 建议按模块拆分为多次迭代 |
| 需求变更（非新增） | 在原 F-XXX 下标注变更，更新 REQ/AC/测试，记录原因 |

## 子 Agent 摘要格式

当本 Skill 作为子 Agent 运行时，返回以下结构化摘要：

```yaml
skill: feature
status: success | failed | interrupted | partial
summary:
  headline: "完整模式 Step 4 完成，新增 F-004"
  details:
    mode: lite | full
    step_reached: 1~6
    dev_workflow_triggered: true | false
    milestones_pending: []   # 仅 Step 6 的 dev-workflow 返回 partial 时，原样透传；此时本信封 status 也为 partial
blockers: []
output_files:
  - docs/devdocs/01-requirements.md
  - docs/devdocs/00-feature-log.md
new_ids:
  features: [F-004]
  entries: [REQ-009, REQ-010]
  acceptance: [AC-016~AC-020]
  tests: [UT-013~UT-015, IT-004]
  tasks: [T-11~T-13]
next_recommended:
  skill: dev-workflow
  args: "T-11~T-13"
```

## 输出

更新 `01-requirements.md`、`02-system-design*.md`、`03-test-*.md`、`04-dev-tasks*.md`、`00-feature-log.md`。
