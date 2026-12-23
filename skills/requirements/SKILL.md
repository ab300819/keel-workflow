---
name: requirements
description: 把想法、模糊或明确的需求、大文档，以及外部参考、调研或评审发现里的改进建议整理为 keel 需求条目。
allowed-tools: Read, Write, Glob, Grep, AskUserQuestion, WebFetch
metadata:
  patterns: [inversion, generator]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# 需求扩写

把想法、文档、截图或明确需求整理为目标（F）、需求条目（REQ）和验收标准（AC），写入 `docs/devdocs/01-requirements.md`（下称 01）。关注用户价值、场景和可测性，分工见[角色与验收](../shared/constraints.md#角色与验收)。接受中英文提问，中文回复和写作。

只写 `docs/devdocs/` 下的 Markdown。技术方案交 system-design（设计阶段），用例交 verify（用例设计阶段）。遇到实现代码、脚本或配置变更，停止并转交 dev-workflow。遵守[共享约束](../shared/constraints.md)，包括只读、恢复和委托范围。

## 选择模式

按[握手与选路规则](../shared/constraints.md#最小握手协议)选模式，再按现场分流或检查前置，缺项说明并停下，执行前报模式和依据。

| 模式 | 原话或握手 task | 现场分流或前置检查 |
|---|---|---|
| 初始 / 增量 | 整理、记录或追加需求，加功能、补验收标准，修订已有条目 | 01 已有目标 F 走增量，无 01 或无 F（含仅有 §1）走初始，保留已有背景 |
| 背景信息 | 补项目背景、领域知识、技术约束或参考资料 | 检查 `docs/devdocs/00-baseline.md` 与 01，按[背景信息](#背景信息)定位写入处 |
| 吸收外部资料 | 吸收外部参考、竞品、调研或审查发现里的改进建议 | 按[吸收外部资料](references/external-insights.md)逐条确认后分流，需求类写 01（无 01 时按初始新建） |
| 设计资产更新 | 登记或更新设计稿、组件库 | 有 01，检查其中是否已有 [design_context](references/design-context.md#schema) |

规范升级另由 pipeline 的 realign 场景在握手 `task` 指明「回扫需求」和范围。有 01 才按[回扫细则](references/realign.md)补结构差距，缺失则说明并停下。`task` 指明「回扫洞察日志」时按[洞察日志回扫](references/insights/realign.md)处理，只要求 `05-insights.md` 存在。

## 初始与增量

**输入路由**（初始 / 增量模式内，按输入形态选一路）：

| 输入 | 做法 |
|---|---|
| 想法或模糊需求 | 先按 [references/exploration.md](references/exploration.md) 澄清，再写 F/REQ/AC |
| 明确需求 | 直接进入收集与确认 |
| 大文档 | 按 [references/large-input.md](references/large-input.md) 切块，逐块走上面两路 |
| 项目里有进行中的 `docs/prd/` | 把其中文件当作输入文档，按上面三路处理；吸收完由用户删除 <!-- health-lint-disable-line skill/retired-term --> |

### 收集与确认

1. 先查设计稿和组件库（步骤 0.5）。增量先按[增量细则](references/incremental-mode.md)扫描编号、读取已有 design_context。初始或缺少该字段时按[探测协议](references/design-context.md#探测协议)询问，结果随文档写入设计资产节。
2. 精化前收集原话（只作必要改写）、来源和日期，写入 §0。增量只追加，缺旧章节标注「缺失历史原始需求」。结合已有上下文、代码库和可用的代码盘点（`docs/codebase-insight.md`）理解需求。有设计资产时判断界面需求是否缺交互状态 AC，拟补项列入确认。
3. 仅初始在分配编号和写文件前，用 AskUserQuestion 展示拆解方案并等用户确认。列出目标及描述、优先级、范围内外、关键决策、F/REQ/AC 预估数量。针对本次需求选 3 个问题检验假设，记录结论和依据，说明最小可交付范围、非目标及删减理由。
4. 按目标逐个写完 REQ 和 AC，更新 F → REQ → AC 追溯矩阵。每个目标完成后及最终确认前按[质量检查](references/ac-quality-rubric.md)自检，自动修复后再展示，不为自检增加交互。与用户确认目标完整性，不添加用户未提及且未确认的功能。
5. 增量只追加，不删除或覆盖已有内容；修订已有条目按[修订既有条目](references/incremental-mode.md#修订既有条目)。标注增量版本和日期，按增量细则返回新增编号列表。

**少确认**只认[编排层下传的 `ceremony: 少确认`](../shared/constraints.md#最小握手协议)。跳过初始方案确认和 3 个假设问题，只保留写入前一次汇总确认，提示风险，逐项交代自行选择的内容和依据，同时写入产物显眼处。

### 何时检查发布合规

平台强制约束（上架元数据 / 图标 / 本地化 / 商标红线 / 隐私披露 / 备案资质）不写业务代码，但缺一项就发布阻塞。清单在 [references/release-compliance.md](references/release-compliance.md)，**按需加载**：

| 级别 | 条件 | 行为 |
|---|---|---|
| **加载清单** | 用户明说「发布 / 上架 / 提审 / 合规 / 平台配置 / 商店」，**或** 01 已有发布合规类的[带档 AC](../shared/constraints.md#义务按档计算)（含[存量约束 CON](../shared/constraints.md#con-标识登记存量)）| 展开命中的组，写 F、REQ（类型 `约束`）和带档 AC |
| **一行提示** | 仅探测到平台制品文件（`Info.plist` / `AndroidManifest.xml` / `manifest.json` / `*.xcodeproj` / `pubspec.yaml` 等），用户没提发布 | ℹ️ 输出**一行**提示，⛔ **不展开任何问题、不追问、不重复提示** |

仅凭文件不要求带档 AC，无信号时不提示。

### 编号和内容

- F-XXX、REQ-XXX、AC-XXX、可选的里程碑 M-XXX 各自全局顺序编号，不嵌套、不复用。续编按[编号扫描](references/incremental-mode.md#编号扫描)和[整词匹配、数值排序](../shared/constraints.md#idscan-word-boundary)，不用快照。旧版需求条目（US）和约束（CON）表只读，新需求一律用 REQ。
- 每个 F 必填优先级（P0/P1/P2，含义见[模板](templates/requirements-template.md)「优先级说明」）和「归属里程碑」，至少一条 [REQ](../shared/constraints.md#req-标识登记)。每条 AC 写验证方式，行为型与制品型按[义务按档计算](../shared/constraints.md#义务按档计算)。带档 AC 优先填 `可执行`（命令、脚本函数、基准或测试编号），填 `人工` 须说明为何不可执行。

### 分段交付

目标清单完成后必须问一次「这些功能要分几段做？每段做完能拿出什么可以实际用的东西？」，初始时附上第 3 步说明的最小可交付范围供用户参考。少确认时并入汇总确认。不追问，不代用户划段，也不按优先级或依赖推断。

- 不分段则省去 §2.5，归属填 `—`。存量已完成的 F 不补划，归属填 `—`。
- 分段时按回答填 §2 归属列和 §2.5。每个[里程碑](../shared/constraints.md#m-标识登记)写一条能走通的使用过程，不列成员，不进 §5 追溯矩阵。验收状态初值为 `⏳ 待验证`，仅由 dev-workflow 在段末根据实际使用结果写 `✅ 已验证`。

## 背景信息

先读[背景收集引导](references/context-mode.md)，目标文件存在时先读对应章节。可直接收集或用 AskUserQuestion 询问，文件用 Read 验证，URL 用 WebFetch 提取摘要。不得写入密钥、密码或内部 URL。

- 有基线按引导区分项目背景与本次变更，补齐 `未知` / `推导待确认` 项并记录依据，只有用户明确说明的项才升为 `用户确认`。不得创建 01。
- 无基线在 01 §1 合并背景、技术约束和参考资料，交用户确认。
- 不生成目标，不探测设计资产，只有需求原话才记入 §0。

## 设计资产更新

接收 pipeline 传入的 design_context，直接调用时收集变更。两者均按[主动推送协议](references/design-context.md#主动推送协议)在 01 新增或合并设计资产节，不拆需求。已有 REQ/AC 且新增 D-XX 设计稿关联界面需求时，检查交互状态 AC，缺失才补。

## 输出文件

01 依次包含 §0 原始需求、§0.5 设计资产（可选）、§1 背景与目标、§2 目标清单、§2.5 里程碑（可选）、§3 需求条目、§4 验收标准、§5 追溯矩阵、§6 约束（仅存量）、§7 范围边界、§8 风险与假设。体积接近[上限](../shared/devdocs-layout.md#三类阈值的分工-不是同一件事)时按[拆分形态](../shared/devdocs-layout.md#拆分形态)，将条目与验收标准拆到 `01-requirements-entries.md`，主文件保留概览与目标。

生成或更新文档时，顶部缺少 `generated_by / spec_version / generated_at` 就停止，按[模板](templates/requirements-template.md)顶部示例补齐 YAML frontmatter，[当前版本](references/realign.md#当前-spec_version)为准。正文按[标记规则](../shared/constraints.md#硬规则)书写，不照抄操作指令。

## 待确认项（needs review）

- F/REQ/AC（含存量 US/CON）中不得把未确认假设写成确定事实；开放问题、范围争议、映射疑问、**待实测 / 待裁决项**必须进入需求文档的 needs review 块或等价待确认区。
- 下游 skill 读取到 needs review 时不得静默忽略；必须在自身输出中延续或请求用户确认。

### needs review 条目必填字段

| 字段 | 规则 |
|---|---|
| `关联` | 关联的 `F-XXX`/`REQ-XXX`/`AC-XXX`（存量可为 `US-XXX`/`CON-XXX`） |
| `问题` | 待确认 / 待实测的具体问题 |
| `归属` | **谁 / 哪个任务在什么条件下必须关掉它**。⛔ 不得留空——没人负责的待定项等于永久待定 |
| `关闭条件` | **可判定的关闭判据**。⛔ 不得写「再看看」「后续观察」这类无判据表述 |
| `提出` | ISO 日期（`YYYY-MM-DD`）。报龄的唯一依据 |
| `下游影响` | 对 system-design（设计阶段）、verify（用例设计阶段）的影响 |

`/sync` 的 audit 阶段按 `提出` 日期报龄，≥120 天 ⚠️ 建议本轮关闭（见 [sync audit-mode.md](../sync/references/audit-mode.md)）。⛔ 目前没有 skill 因超龄阻塞流程。

```markdown
### needs review

- **关联**：AC-021
  **问题**：无授权选片架构下 NSPhotoLibraryUsageDescription 是否仍必需
  **归属**：下一个触碰照片库链路的任务
  **关闭条件**：实测删除该 key 后 PHPickerViewController 选片仍成功
  **提出**：2026-05-12
  **下游影响**：影响 02 权限模块章节与 AC-021 的验证方式
```

## 子 Agent 摘要格式

**yaml-summary-v1 envelope**：见 [skills/shared/constraints.md § 2](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot)

**summary.details 私有字段**：

| 字段 | 值域 / 示例 |
|---|---|
| `mode` | 初始 ↔ `initial`、增量 ↔ `incremental`、背景信息 ↔ `context`、吸收外部资料 ↔ `insights`、设计资产更新 ↔ `update-design` |
| `feature_count` / `entry_count` / `acceptance_count` | 本次生成或更新的 F/REQ/AC 数量 |
| `coverage` | F→REQ→AC 追溯覆盖率或缺口数 |
| `quality_checks` | 条目质量 / AC 可测试性 / [Given/When/Then 完整性](references/ac-quality-rubric.md#格式完整性)自检结果 |

**产物字段**：`output_files` 列出 `docs/devdocs/01-requirements.md` 等产物；`new_ids.features` / `new_ids.entries` / `new_ids.acceptance` 记录 `F-001~F-003`、`REQ-001~REQ-008`、`AC-001~AC-015`；`next_recommended.skill` 通常为 `system-design`。

## 协作

pipeline 功能流程和 bugfix 可委托追加需求。retrofit 建立基线后，首个新需求从 F-001 起，存量代码不编号。外部资料在[吸收外部资料](references/external-insights.md)阶段确认后分流，决策类交 system-design（设计），经验类交 sync（沉淀经验）。

初始完成建议进入 system-design（设计阶段），增量也可交 verify（用例设计阶段）。补背景后，基线项目可由 pipeline 功能流程发起首个需求，否则继续定义目标或进入设计。文档大改后建议用 agent-memory 同步记忆文件。
