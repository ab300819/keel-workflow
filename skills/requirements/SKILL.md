---
name: requirements
description: 把想法、模糊或明确的需求、大文档，以及外部参考、调研或评审发现里的改进建议整理为 keel 需求条目。
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, AskUserQuestion, WebFetch
metadata:
  patterns: [inversion, generator]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# 需求扩写

把想法、文档、截图或明确需求整理为目标（F）、需求条目（REQ）和验收标准（AC）。条目经 `.keel/bin/keel` 写成记录，`docs/devdocs/01-requirements.md`（下称 01）里的条目表、追溯表由工具生成，论述章节手写。关注用户价值、场景和可测性，分工见[角色与验收](../shared/constraints.md#角色与验收)。接受中英文提问，中文回复和写作。

只写 `docs/devdocs/`。技术方案交 system-design（设计阶段），用例交 verify（用例设计阶段）。遇到实现代码、脚本或配置变更，停止并转交 dev-workflow。遵守[共享约束](../shared/constraints.md)，包括只读、恢复和委托范围。命令报错时按提示改；要写 01 或条目，而没有进行中的需求时，先做 pipeline 的[开始需求](../pipeline/SKILL.md#开始需求)；只补 `00-baseline.md` 的不用。垫片缺失与退出码见 [keel 工具](../shared/constraints.md#keel-工具)。

## 选择模式

按[握手与选路规则](../shared/constraints.md#最小握手协议)选模式，再按现场分流或检查前置，缺项说明并停下，执行前报模式和依据。

| 模式 | 原话或握手 task | 现场分流或前置检查 |
|---|---|---|
| 初始 / 增量 | 整理、记录或追加需求，加功能、补验收标准，修订已有条目 | `keel list goal` 已有目标走增量，没有走初始，保留已有背景 |
| 背景信息 | 补项目背景、领域知识、技术约束或参考资料 | 检查 `docs/devdocs/00-baseline.md` 与 01，按[背景信息](#背景信息)定位写入处 |
| 吸收外部资料 | 吸收外部参考、竞品、调研或审查发现里的改进建议 | 按[吸收外部资料](references/external-insights.md)逐条确认后分流，需求类按初始或增量写入 |
| 设计资产更新 | 登记或更新设计稿、组件库 | 有 01 或已有任务卡；没有 01 的先 `keel doc new requirements`，再看有没有 [design_context](references/design-context.md#schema) |

规范升级另由 pipeline 的 realign 场景在握手 `task` 指明「回扫需求」和范围。有 01 才按[回扫细则](references/realign.md)处理，缺失则说明并停下。

## 初始与增量

**输入路由**（初始 / 增量模式内，按输入形态选一路）：

| 输入 | 做法 |
|---|---|
| 想法或模糊需求 | 先按 [references/exploration.md](references/exploration.md) 澄清，再写 F/REQ/AC |
| 明确需求 | 直接进入下面的步骤 |
| 大文档 | 按 [references/large-input.md](references/large-input.md) 切块，逐块走上面两路 |
| 项目里有进行中的 `docs/prd/` | 把其中文件当作输入文档，按上面三路处理；吸收完由用户删除 <!-- health-lint-disable-line skill/retired-term --> |

### 步骤

1. **准备输入**。查设计稿和组件库：还没有 design_context 时按[探测协议](references/design-context.md#探测协议)询问。读已有上下文、代码库和代码盘点（`docs/codebase-insight.md`）了解现状。增量另读[增量细则](references/incremental-mode.md)和已有条目。
2. **列执行者与目标，给用户确认**（需求拆解方案）。先读 [finding-acs.md](references/finding-acs.md)，有功能需求时连同它指向的 [usecase.md](references/usecase.md)。列出谁、想达成什么，归成目标（F）与需求条目（REQ），附优先级、范围内外和关键取舍；有设计资产时判断界面需求缺哪些交互状态。初始时再针对本次需求选 3 个问题检验假设，记录结论和依据，说明最小可交付范围及删减理由。用 AskUserQuestion 确认，⛔ 确认前不写入。不添加用户未提及且未确认的功能。目标确认后，按[分段交付](#分段交付)问一次怎么分段。
3. **建 01**。没有 01 时 `.keel/bin/keel doc new requirements`。「原始需求」里，用户原话照写；来源是文档的，按块写要点、关键原句和出处，不全文照抄。都注明来源和日期；增量只追加。再写「背景与目标」「范围边界」，把 design_context 写进「设计资产」；「风险与假设」没有内容就整节删掉。
4. **成组写入**。按目标逐个写，见[成组写入](#成组写入)。要引用别的目标的条目，先写那个目标。
5. **检查**。每个目标写完按[质量检查](references/ac-quality-rubric.md#写完逐条过)自检，自动修复，不为自检增加交互。全部写完跑 `.keel/bin/keel trace`：「没有 REQ」「没有 AC」「确认步骤没有失败 AC」现在就补；「没有用例」「没有任务卡」由后面的阶段补。再跑 `.keel/bin/keel doc check`，补上空的必填章节。
6. **请用户最终确认**目标是否完整，并列出全部待确认的 Q。

**少确认**只认[编排层下传的 `ceremony: 少确认`](../shared/constraints.md#最小握手协议)。跳过第 2 步的确认和 3 个假设问题，只保留写入前一次汇总确认，提示风险，逐项交代自行选择的内容和依据，同时写进 01 的「背景与目标」开头。

### 成组写入

一次写一组，条目之间用 `ref` 起的 `@名字` 互相引用，文字里提到同组条目也写 `@名字`（如 `@renew 规则「续借条件」`），写入时换成编号；有一条不合格就整组不写，按提示改完重跑。字段与取值看 `.keel/bin/keel schema <类型>`。

```bash
.keel/bin/keel add <<'EOF'
[
  {"kind": "goal", "ref": "@g", "title": "读者能自己续借图书", "why": "现在续借要到柜台排队", "priority": "P0", "origin": "用户口述"},
  {"kind": "req", "ref": "@renew", "goal": "@g", "type": "功能", "title": "续借一本在借图书", "actor": "读者",
   "preconditions": "读者已登录", "non_goal": "批量续借",
   "steps": [
     {"text": "读者选择一本在借图书并要求续借"},
     {"ref": "@check", "text": "系统确认这本书符合规则「续借条件」"},
     {"text": "系统按规则「续借时长」延后应还日期，并显示新的日期"}
   ],
   "rules": [
     {"name": "续借条件", "text": "没有逾期，没有被别人预约，且续借未满 2 次"},
     {"name": "续借时长", "columns": ["读者类型", "延长"], "rows": [["普通", "14 天"], ["教师", "30 天"]]}
   ]},
  {"kind": "ac", "req": "@renew", "condition": "当读者续借一本符合规则「续借条件」的书时", "subject": "系统", "response": "按规则「续借时长」延后应还日期，并显示新的日期", "verify": "接口测试：按规则表逐行续借一次，核对新日期"},
  {"kind": "ac", "req": "@renew", "condition": "如果续借中途失败", "subject": "系统", "response": "保持原应还日期不变", "verify": "接口测试：保存时注入错误，核对日期未变"},
  {"kind": "ac", "req": "@renew", "at": "@check", "condition": "当这本书不符合规则「续借条件」时", "subject": "系统", "response": "拒绝续借，提示不符合哪一条并结束", "verify": "接口测试：用逾期、有预约、已续借 2 次的书各试一次，核对提示"},
  {"kind": "req", "ref": "@fast", "goal": "@g", "type": "非功能", "title": "续借接口在高峰期够快"},
  {"kind": "ac", "req": "@fast", "condition": "在 200 并发续借期间", "subject": "续借接口", "response": "在 P95 500 毫秒内返回", "verify": "压测：200 并发持续 5 分钟，看 P95"},
  {"kind": "question", "refs": ["@renew"], "question": "逾期一天以内的书能不能续借？", "where": "原文只说「逾期不能续借」，没说有没有宽限", "handling": "暂按不能续借", "impact": "影响规则「续借条件」", "owner": "馆方业务负责人"}
]
EOF
```

命令按顺序输出新编号，每行一个；01 的条目表随之更新。改和删见[修订既有条目](references/incremental-mode.md#修订既有条目)。

### 编号和内容

- **编号**由工具分配，⛔ 不手写、不预估。论述章节里只引用已有编号；写历史编号或举例放进反引号。
- **REQ 的类型**只问一句：「这一条是否新增或改变了使用者（或外部系统）能完成的事，或系统对他们的反应？」是就填功能，否就填非功能。
- **优先级**：P0 核心，必须实现；P1 重要，应该实现；P2 增强，可以实现。
- **目标**也可以是技术工作（整理、迁移、合规）。`why` 写为什么做、谁受益；用户没说就留空，⛔ 不编造。
- **规则**写进它所属 REQ 的 `rules`，正文用 `规则「名字」` 引用；几条 REQ 共用的，放在最先定义它的那条，别处写 `REQ-N 规则「名字」`。
- **原文有矛盾**时按[矛盾处理](references/finding-acs.md#原文有矛盾时)。

### 何时检查发布合规

平台强制约束（上架元数据 / 图标 / 本地化 / 商标红线 / 隐私披露 / 备案资质）不写业务代码，但缺一项就发布阻塞。清单在 [references/release-compliance.md](references/release-compliance.md)，**按需加载**：

| 级别 | 条件 | 行为 |
|---|---|---|
| **加载清单** | 用户明说「发布 / 上架 / 提审 / 合规 / 平台配置 / 商店」，**或** 01 已有发布合规类的[带档 AC](../shared/constraints.md#义务按档计算) | 展开命中的组，按清单的[产出规则](references/release-compliance.md#产出规则)写 F、REQ 和 AC |
| **一行提示** | 仅探测到平台制品文件（`Info.plist` / `AndroidManifest.xml` / `manifest.json` / `*.xcodeproj` / `pubspec.yaml` 等），用户没提发布 | ℹ️ 输出**一行**提示，⛔ **不展开任何问题、不追问、不重复提示** |

仅凭文件不要求带档 AC，无信号时不提示。

### 分段交付

目标清单确认后、写入前，必须问一次「这些功能要分几段做？每段做完能拿出什么可以实际用的东西？」，初始时附上第 2 步说明的最小可交付范围供用户参考。少确认时并入汇总确认。不追问，不代用户划段，也不按优先级或依赖推断。

- 不分段就不写里程碑。
- 分段时每段写一条[里程碑](../shared/constraints.md#m-标识登记)，目标的 `milestone` 指向它，可以在同一组里写：`{"kind": "milestone", "ref": "@m", "goal": "读者能在手机上续借并看到新日期"}`。`goal` 写一条能走通的使用过程，不写「完成某几个目标」：段末由用户照它实际走一遍。
- 后一段的任务不得被前一段依赖，出现就说明划分错了。
- 验收结果只由 dev-workflow 在段末根据实际使用结果写：`.keel/bin/keel set M-N`，把 `acceptance` 改为 `已验证` 或 `验证中发现问题`。

## 待确认

没有依据的假设不得写成确定事实。原文矛盾、缺失、范围争议和待实测的事都记成 Q，写法见[成组写入](#成组写入)的最后一条：

- `question` 写到能判定怎样算问清，不写「再看看」；`where` 写冲突或缺口在哪；`handling` 写没定之前按哪个写，没有就留空；`owner` 写谁来定。
- `.keel/bin/keel list question` 看清单和已挂天数。问清后 `.keel/bin/keel set Q-N`，给出 `status`（`已确认` / `不再需要`）和 `answer`，并同步改受影响的条目。还有待确认的 Q 时需求不能收尾。
- 下游 skill 遇到相关的 Q 不得静默忽略，在自身输出中延续或请用户确认。

## 背景信息

先读[背景收集引导](references/context-mode.md)，目标文件存在时先读对应章节。可直接收集或用 AskUserQuestion 询问，文件用 Read 验证，URL 用 WebFetch 提取摘要。不得写入密钥、密码或内部 URL。

- 有基线按引导区分项目背景与本次变更，补齐 `未知` / `推导待确认` 项并记录依据，只有用户明确说明的项才升为 `用户确认`。不得创建 01。
- 无基线在 01「背景与目标」合并背景、技术约束和参考资料，交用户确认；没有 01 先用 `keel doc new requirements` 建。
- 不生成目标，不探测设计资产，只有需求原话才记入「原始需求」。

## 设计资产更新

接收 pipeline 传入的 design_context，直接调用时收集变更。两者均按[主动推送协议](references/design-context.md#主动推送协议)在 01 新增或合并设计资产节，不拆需求。已有条目且新增设计稿关联界面需求时，检查交互状态 AC，缺失才补。

## 01 文件

`keel doc new requirements` 建好骨架，章节标记与标题由工具定，只写标题下面的正文；目标清单、里程碑、需求与验收标准、待确认、追溯这几节由工具生成，⛔ 不手改。手写部分接近[上限](../shared/devdocs-layout.md#两类阈值的分工-不是同一件事)时，选出要拆的章节：`.keel/bin/keel doc split docs/devdocs/01-requirements.md --section <章节> --slug <短名>`。正文按[标记规则](../shared/constraints.md#硬规则)书写，不照抄操作指令。

## 子 Agent 摘要格式

**yaml-summary-v1 envelope**：见 [skills/shared/constraints.md § 2](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot)

**summary.details 私有字段**：

| 字段 | 值域 / 示例 |
|---|---|
| `mode` | 初始 ↔ `initial`、增量 ↔ `incremental`、背景信息 ↔ `context`、吸收外部资料 ↔ `insights`、设计资产更新 ↔ `update-design` |
| `feature_count` / `entry_count` / `acceptance_count` | 本次生成或更新的 F/REQ/AC 数量 |
| `coverage` | `keel trace` 的输出 |
| `quality_checks` | [质量检查](references/ac-quality-rubric.md#写完逐条过)自检结果 |
| `open_questions` | 待确认的 Q 编号 |

**产物字段**：`output_files` 列出 `docs/devdocs/01-requirements.md` 等产物；`new_ids.features` / `new_ids.entries` / `new_ids.acceptance` 填 `keel add` 返回的编号；`next_recommended.skill` 通常为 `system-design`。

## 协作

pipeline 功能流程和 bugfix 可委托追加需求。retrofit 建立基线后存量代码不编号，编号从首个新需求起。外部资料在[吸收外部资料](references/external-insights.md)阶段确认后按[去向](references/external-insights.md#去向)分流。

初始完成建议进入 system-design（设计阶段），增量也可交 verify（用例设计阶段）。有原始需求文档时，写完由 verify 换一个上下文对着原文回查，写的人不自查。补背景后，还没有需求的项目可由 pipeline 功能流程发起首个需求，否则继续定义目标或进入设计。文档大改后建议用 agent-memory 同步记忆文件。
