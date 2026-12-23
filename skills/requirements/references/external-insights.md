# 吸收外部资料（洞察）

requirements 的「吸收外部资料」阶段：把 UI/UX 审查、文档调研、外部参考（竞品、最佳实践、开源项目）和内部反馈里的改进建议整理成洞察，经用户确认后分流。用户可以直接描述，也可以给 URL（用 WebFetch 提取摘要）或审查报告文件。各来源的输入方式、关注点和示例见 [source-types.md](insights/source-types.md)，完整对话示例见 [examples.md](insights/examples.md)。

## 流程

1. 识别来源，逐条整理建议：标明来源（外部参考附链接）、现状、建议、影响范围、优先级。
2. 用 AskUserQuestion 确认。批量确认前展示完整列表；每条给出建议类别和一句理由，由用户确认或改判；拒绝的建议记录原因。⛔ 未经确认不写入任何去处。
3. 按类别分流（⛔ 不得一律塞进 01）：

| 这条洞察是什么 | 去哪 | 谁写 |
|---|---|---|
| **需求**（要做一件新的事） | `01-requirements.md` | 本阶段直接写，01 对需求类洞察是唯一内容源 |
| **决策**（为什么这么定、权衡了什么） | `02-system-design.md` 的「设计变更记录（ADR 格式）」节，`ADR-XXX` | 交 system-design（设计），握手 `task` 写明要落的 ADR 和来源 INS |
| **经验**（下次遇到同类问题怎么办） | `docs/devdocs/patterns/` | 交 sync（沉淀经验） |
| **一次性观察**（这次特有、不会再遇到） | 丢弃 | — |
| **缺陷** | 走 bugfix | 交 bugfix |

4. 在 `05-insights.md` 记录变更日志，状态改为 🔄 已转化。
5. 逐条判断架构影响后建议下一步（见[下一步](#下一步)）。

## 写入 01

⛔ 不自造格式，照 [需求模板](../templates/requirements-template.md) 的现有结构写三处，下游（pipeline 功能流程 / system-design / verify）只认这个结构。编号续编跑 `health-lint --next-id INS`（规则见 [requirements 的编号规则](../SKILL.md#编号和内容)），建议编号用 `INS-XXX`。

| 写到哪 | 写什么 |
|---|---|
| §2 目标表 | 新 `F-XXX`；「来源」列填 `INS-XXX`；优化或技术改进类在目标名称后标 `[优化]` / `[技术债务]`；「变更历史」填本次版本 |
| §3 需求条目 | 该 F 下至少一条 `REQ-XXX`（⛔ 新增 F 必须有对应 REQ） |
| §4 验收标准 | 挂在对应 REQ 下的 `AC-XXX`，逐条可验证 |

## 洞察变更日志

**文件**：`docs/devdocs/05-insights.md`。只记录 INS 编号、来源、确认时间、状态和转化目标，不重复需求内容，避免与 01 双写不同步。文件头必填 frontmatter（回扫依据，`generated_by` 是产物标识，沿用 `insights`）：

```yaml
---
generated_by: insights
spec_version: ins.v1
generated_at: 2026-04-23T10:30:00+08:00
---
```

```markdown
## 洞察变更日志

| INS 编号 | 来源 | 确认时间 | 状态 | 转化目标 |
|----------|------|----------|------|----------|
| INS-001 | 🎨 UI/UX 审查 | 2024-01-15 | 🔄 已转化 | F-015, AC-030~031 |
| INS-002 | 📄 文档调研 | 2024-01-15 | ❌ 已拒绝 | -（原因：优先级不足） |
```

单条建议的展示格式：

```markdown
### INS-001: <建议标题>

| 属性 | 内容 |
|------|------|
| **来源** | 🎨 UI/UX 审查 / 📄 文档调研 / 🔍 外部参考 / 💡 内部反馈 |
| **参考** | <来源链接或描述> |
| **现状** | <当前问题或不足> |
| **建议** | <改进建议> |
| **影响范围** | <涉及模块/功能> |
| **优先级** | P0 / P1 / P2 |
| **状态** | ⏳ 待确认 / ✅ 已确认 / ❌ 已拒绝 / 🔄 已转化 |
```

规范升级后的回扫由 pipeline 的 realign 场景调度，细则见 [insights/realign.md](insights/realign.md)：只按当前 `ins.v1` 补字段和格式，不新增 INS。

## 下一步

逐条判断有没有架构变更，判据与 [pipeline 功能流程的判定表](../../pipeline/references/feature-flow.md#自动模式检测三档)相同，每条写「是 / 否 + 依据」，连同建议路径交用户确认，⛔ 不经确认不进入下游。每次委托都在握手 `task` 写明阶段。

- 无架构变更 → verify（用例设计）
- 有架构变更 → system-design（设计）→ verify（用例设计）

两路之后都是 system-design（拆任务）→ verify（开发就绪）→ dev-workflow，⛔ 不跳过用例设计和开发就绪。

摘要 `summary.details` 在 requirements 私有字段之外加：`source_type`（ui_review / doc_research / external_ref / internal_feedback）、`insights_collected`、`insights_confirmed`、`insights_rejected`；`new_ids` 加 `insights`；`output_files` 列出 01 与 `05-insights.md`。
