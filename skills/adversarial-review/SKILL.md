---
name: adversarial-review
description: >
  需要外部第三方独立审查计划、设计或代码，或独立出方案、独立调研，或要 second opinion 时使用。
  内部自检用 verify；代码规范检查用 standards。
allowed-tools:
  - Read
  - Glob
  - Grep
  - Bash
  - AskUserQuestion
  - Task
  - mcp__codex-mcp__delegate-task
  - mcp__codex-mcp__check-task
  - mcp__codex-mcp__review-code
  - mcp__codex-mcp__reply-task
  - mcp__codex-mcp__rework-task
  - mcp__codex-mcp__accept-task
  - mcp__codex-mcp__retry-task
metadata:
  patterns: [reviewer, convergence-breaker]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# 对抗性审查（Adversarial Review）

调用外部 LLM 充当第三方：审查当前工作并逐条验证结论、通过审查循环达成共识；或独立出方案、独立调研，再与我方对照。外部审查方有 codex 与 agy 两个，可以单用一方，也可以两方并行做交叉验证（规则见 [references/cross-validation.md](references/cross-validation.md)）。

接受中英文提问，中文回复。

## 运行模式

```
/adversarial-review                    # 默认：审查工作区全部修改（staged + unstaged）
/adversarial-review <file>...          # 审查指定文件，按下文「审查通道」自动判断类型
```

审查对象可以是：工作区 diff（默认）、指定文件、方案文本、或当前对话中的方案描述。

**独立出方案 / 独立调研**：用户要第三方从问题出发独立给答案（而非审查已有产物）时，⛔ 不走下文 S1–S6，改按 [references/independent-work.md](references/independent-work.md) 执行——brief 只给用户原话与硬约束、不给我方方案；复用 S2.5 询问、S3 调度与截断规则；消费时只核实事实断言与分歧，不算问题分、不熔断。

## 核心工作流

```
S1 上下文收集 → S2 构建审查 brief → S2.5 询问审查方式（双方 / 只 codex / 只 agy）
    → S3 外部审查调度（选双方时并行）→ S4 展示审查结论（两方分别展示）
    → S4.5 对齐两方意见（仅双方）→ S5 逐条验证（含跨轮追踪 + 快照生成）
        → S6 用户确认
            ├── 接受建议 → 输出修复方案 → 重新提交审查（→ S3）
            ├── 全部驳回 → 生成最终报告 → 结束
            ├── ⚠️ 预警（R2: score 未下降；R3+: score 未下降 或 new_issues > 0）→ 展示趋势，不阻塞
            ├── 🔴 收敛熔断（R3+ score 未下降）→ 复盘 → 用户决策
            └── ⛔ 安全上限（默认 5 轮）→ 强制熔断 → 用户可解除继续
```

---

### S1 上下文收集

**目标**：搞清楚审查什么、为什么会有这些修改。

**审查对象确定**（按优先级）：
1. **默认**：无参数时，运行 `git diff` + `git diff --staged` 收集工作区全部修改
2. **指定文件**：用户给出文件路径时只审这些文件
3. **对话上下文**：如果用户刚在对话中讨论了一个方案并说"审查一下"，将对话中的方案作为审查对象
4. **兜底**：工作区无变更且无参数 → 用 AskUserQuestion 询问用户

**审查通道**（不靠参数，按审查对象判断）：审查对象全是文档类（`.md`、`.txt`、对话里的方案）→ 文本通道，截断看尾标记；含任何代码文件，或默认审工作区 diff → 结构化 JSON 通道，截断看 `verdict`。混合时走结构化通道，它的截断判据覆盖全部输出。文本通道里，用户原话点名「方案」「设计」用方案审查措辞，否则用文档审查措辞。

**必须收集的上下文**：
- 变更的内容（diff / 文件 / 方案文本）
- 变更的原因（WHY）——为什么会产生这些修改？解决什么问题？
- 审查类型——是方案评审、代码审查、还是文档内容审查？
- （可选）用户特别关注的风险领域

收集方式：优先从 git log、PR 描述、对话历史中推断变更原因。推断不出时用 AskUserQuestion 询问。

### S2 构建审查 Brief

将收集到的上下文打包为结构化的审查请求：

```markdown
## 审查请求

**审查类型**：方案评审 / 代码审查 / 文档审查
**变更原因**：<为什么有这些修改>
**审查对象**：
<变更内容：diff / 文件内容 / 方案文本>

**审查维度**：
1. 正确性：逻辑是否成立？实现是否正确？
2. 完整性：是否有遗漏的场景或边界条件？
3. 可行性：方案/实现是否可行？有无技术障碍？
4. 风险：有哪些潜在风险或副作用？

**输出要求**：
对每条发现，提供：
- id：AR-001, AR-002...
- severity：P1（阻塞）/ P2（应修复）/ P3（建议，可选）。⛔ 只报影响**正确性或已声明需求**的缺口，不凑数——门槛见 [references/finding-verification-rubric.md](references/finding-verification-rubric.md) § 发现门槛
- description：问题描述
- location：具体位置（文件:行号 或 文档段落）
- suggestion：修复建议
```

### S2.5 询问审查方式

先探测两方是否可用（窗口实例与命令行两层，任一可用即可，见 [hcom-instances.md](references/hcom-instances.md)），再问用户一次：双方共同审查、只用 codex、还是只用 agy。何时不问、选项怎么写、无法提问时的默认值，见 [cross-validation.md § 询问审查方式](references/cross-validation.md)。

### S3 外部审查调度

调用外部 LLM 执行审查。两方怎么并用见 [cross-validation.md](references/cross-validation.md)，送达优先用 hcom 窗口实例（见 [hcom-instances.md](references/hcom-instances.md)），不可用或卡住才落回命令行通道。codex 一侧的降级链（首次探测定首选通道，每轮允许临时降级）：

1. **T1 codex CLI**（优先）
2. **T1b codex CLI · 备用计费后端**：只在额度耗尽时用，同模型只换计费后端，优先于 T2
3. **T2 codex-mcp**（次选）
4. **T3 Task 子 Agent**（兜底，条件见 [cross-validation.md § 一方失败](references/cross-validation.md)）：同模型同盲区，结论标「本轮降级审查」

各级命令、失败分类、截断判定、JSON 校验优先级与额度耗尽时的处置见 [集成文档](references/external-reviewer-integration.md)，agy 见其 § agy CLI。

### S4 展示审查结论

> **⛔ 禁止继续：必须先原样展示外部审查者的完整发现列表，不做任何修改、过滤或重排**
> 恢复方式：如果跳过了此步骤，回到 S4 重新展示原始结论

展示格式：

```
## 外部审查结论（原始）

审查方式：hcom 窗口实例 / codex CLI / codex-mcp / agy CLI / 独立子 Agent
发现数量：X 条

---

> 以下为外部审查者的原始输出，未经修改。

<完整的审查结论>
```

这一步的意义：让用户和当前 Agent 都先完整看到外部视角，避免选择性呈现。双方模式下两方的原始输出**各展示一份**，⛔ 不合并。

### S4.5 对齐两方意见（仅双方）

把两方发现合并成一份列表，每条标来源（`both` / `codex` / `agy` / `conflict`），再进入 S5。判定同一问题的标准、各来源的处置、冲突核不清时交用户裁定，见 [cross-validation.md § 对齐](references/cross-validation.md)。⛔ 来源不降低验证要求：两方都提的发现照样逐条验证。

### S5 逐条验证

对每条审查发现进行独立验证。详见 [`references/finding-verification-rubric.md`](references/finding-verification-rubric.md)。

**跨轮问题关联**（第 2 轮起执行）：

在逐条验证之前，先建立本轮 finding 与上轮的关联：

1. **显式继承**：如果本轮 finding 对应上轮同位置、同类问题，继承原 ID（如上轮 AR-001 本轮仍为 AR-001）
2. **语义兜底**：对未显式继承的 finding，Agent 做语义匹配——如果本质是同一问题，标注 `recurring_from: <原ID>`
3. **新问题标识**：无法关联到任何上轮 finding 的，标注 `origin: new`

每条 finding 的最终标注：`recurring`（跨轮复现，无论来自 ID 继承还是语义匹配，均以 `recurring_from` 记原 ID）/ `new`（本轮新增）。

对每条发现：

1. **事实核查**：读取相关代码/文档，确认审查者描述的事实是否属实
2. **上下文检查**：审查者是否缺少关键上下文导致误判？
3. **判定**：
   - ✅ **确认**（真实问题）→ 提出修复方案
   - ❌ **驳回**（误报）→ 提供具体反驳证据（为什么不是问题？）
   - ⚠️ **部分正确** → 说明哪部分成立、哪部分不适用
4. **标注严重程度**：P1 / P2 / P3

**关键原则**：
- 驳回不能只说"不同意"，必须引用具体代码/文档作为反驳证据
- 确认必须给出修复方案
- 如果验证过程中发现审查者没提到的新问题，也记录下来（标注为"自查发现"）

**轮次快照生成**：

S5 验证完成后，生成本轮结构化快照并追加到 `round_history`：

```yaml
round: N
issue_score: <加权计算，见"审查循环与熔断"节>
confirmed: X
rejected: X
partial: X
new_issues: X          # origin: new 的 finding 数
recurring: X           # 跨轮复现的 finding 数
by_severity:
  P1: X
  P2: X
  P3: X
```

### S6 用户确认

展示验证后的发现列表，向用户确认：

```
## 验证结果摘要

| 指标 | 数量 |
|------|------|
| ✅ 确认（真实问题） | X |
| ❌ 驳回（误报） | X |
| ⚠️ 部分正确 | X |
| P1 | X |
| P2 | X |

### 需要确认的修复方案

1. **AR-001**（P1）：<问题> → 建议修复：<方案>
2. **AR-003**（P2）：<问题> → 建议修复：<方案>
...
```

### 趋势预警（第 2 轮起展示）

如果 `round_history` 中本轮 issue_score >= 上轮：

```
⚠️ 预警：本轮问题分未下降（{上轮分} → {本轮分}）
  - 新增问题：{new_issues} 条
  - 复现问题：{recurring} 条
  - 如果下一轮仍未收敛，将触发熔断复盘
```

如果本轮 issue_score 下降但 new_issues > 0（第 3 轮及以后）：

```
ℹ️ 注意：问题分下降（{上轮分} → {本轮分}），但仍有 {new_issues} 条新增问题
```

预警不阻塞流程，用户仍可选择继续。

用 AskUserQuestion 询问用户：
- **接受修复方案**：输出修复建议详情。本 skill 自始至终只读——修改由宿主 Agent 在本 skill 之外实施，改完再重新收集变更、提交审查（→ S3，新一轮，沿用首轮选定的审查方式）
- **部分接受**：选择性确认，其余驳回
- **全部驳回**：记录驳回理由，生成最终报告，结束
- **结束审查**：不再继续循环，生成最终报告

---

## 审查循环与熔断

### 加权问题分

每轮的问题分综合衡量问题的数量、严重程度和来源：

```
issue_score = Σ(finding_score)
finding_score = base_score(severity, verdict) × origin_multiplier
verdict ∈ {confirmed, partial}    # rejected 不计分
```

单条 finding 的 base_score：

| 严重程度 | 基础分（confirmed） | 基础分（partial） |
|---------|---------------------|-------------------|
| P1      | 8                   | 4                 |
| P2      | 3                   | 1.5               |
| P3      | 1                   | 0.5               |

来源乘数（与基础分相乘）：

| 来源 | 乘数 | 理由 |
|------|------|------|
| recurring（跨轮复现） | ×1.5 | 问题跨轮未解决 |
| new（新增） | ×2 | 修复引入新问题是严重信号 |
| 其他 | ×1 | 首轮发现或已有问题 |

示例：1 个 recurring P1 + 1 个 new P2 = 8×1.5 + 3×2 = 18

### 收敛检测

> ⛔ **手动直敲 `codex exec` 做多轮审查，同样计轮次、同样适用本节熔断。**
>
> 故从第 2 轮起须自记 `round_history`（轮次 / 发现数 / 是否出现新形状问题），命中任一熔断条件即停下复盘，⛔ 不得因「这次是手动跑的」豁免。**手动模式专属判据**：连续 2 轮发现的问题形状都与前几轮不同 → 扫描判据一直在追上一轮的发现，覆盖面不收敛 → 🔴 熔断，回头问方向是否错了（见 [constraints.md](../shared/constraints.md) `confirm/scope-inflation`）。

收敛判定基于 `round_history` 中 issue_score 的趋势：

**第 2 轮结束**：
- score 下降 → 收敛中，继续
- score 持平或上升 → ⚠️ 预警（S6 展示，不阻塞）

**第 3 轮及以后**：
- score 下降且 new_issues == 0 → 收敛中，继续
- score 下降但 new_issues > 0 → ⚠️ 预警（问题在变化而非收敛）
- score 持平或上升（`score[n] >= score[n-1]`）→ 🔴 触发熔断

**安全上限**（默认 5 轮）：
- 无论趋势如何 → ⛔ 强制熔断
- 用户可在熔断决策时选择解除：将 `max_rounds` 提升为 `current_round + 3`，给予 3 轮新空间，并在报告中记录新上限值

### 熔断复盘

> **⛔ 禁止继续：收敛检测或安全上限触发时必须执行熔断复盘，不得跳过**
> 恢复方式：用户在复盘后选择继续/接受/回退/升级

触发时按 [references/breaker-retro.md](references/breaker-retro.md) 执行 4 步：趋势数据展示 → 根因分析 → 改动合理性评估 → 用户决策（继续 / 接受 / 回退 / 升级）。

---

## 审查报告

审查结束时（用户选择结束或熔断后接受），按 `templates/review-report.md` 模板生成最终报告。

报告输出位置：展示在对话中。如果用户需要保存，告知用户文件路径建议。

---

## Skill 协作

| 场景 | 协作 Skill | 说明 |
|------|-----------|------|
| 系统设计审查 | `/system-design` | 设计完成后调用对抗审查验证方案可行性 |
| dev-workflow 组审查 / dev-flow 集中审查的外审 | `/dev-workflow`、`/dev-flow` | 以 embedded-headless 模式复用调用契约，选与宿主异族的外审方，见 [external-reviewer-integration.md § embedded-headless 模式](references/external-reviewer-integration.md#embedded-headless-模式dev-workflow-组审查) |

---

## 子 Agent 摘要格式（yaml-summary-v1）

按 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 返回。blockers 列出确认的 P1（如 `"P1: <发现描述>"`）。`summary.details` 私有字段：

```yaml
review_target: "工作区 diff / 文件路径 / 方案描述"
review_type: "代码审查 / 方案评审 / 文档审查 / 独立方案 / 独立调研"
review_method: cross | codex-hcom | codex-cli | codex-cli-alt | codex-mcp | agy-hcom | agy-cli | task-subagent  # 两方都成功填 cross，否则填实际生效的通道
primary_method: codex-hcom | codex-cli | codex-mcp | task-subagent | null  # 首次探测锁定，未启用 codex 填 null；⛔ 不含 codex-cli-alt（T1b 不参与首选探测）
fallback_events: []          # 降级事件列表，如 ["R2: codex-cli→codex-cli-alt (quota)"]
truncated: false             # ⛔ true = 本轮有输出但无裁决，findings 不可信
quota_exhausted: false       # 本轮是否遇到额度/限流耗尽
reset_hint: null             # 额度重置时间（原文照抄，如 "7:48 PM"）；无则 null
degraded_detection: false    # true = 实际走了 T3，检出率低于外部审查
reviewers: []                # 每个审查方的 name / method / status / reason
single_reviewer: false       # true = 本轮实际只有一方
agreement: {both: 0, single_source: 0, conflict: 0, unresolved_conflict: 0}
# ↑ 三个字段及 truncated 等在双方模式下的含义见 references/cross-validation.md § 摘要字段
rounds: 1
issue_scores: [22]          # 各轮问题分
breaker_reason: null         # convergence | safety_limit | null
total_findings: 5
confirmed: 3
rejected: 1
partial: 1
p1_count: 2
p2_count: 1
p3_count: 0
```
